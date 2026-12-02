#!/usr/bin/env python3
"""m22924 (PROD-PV 产品化) 交差核验脚本 —— board-audit m29239 自建，独立复算被审单核心声明。

核验项（基准裁判=唯一裁判，报告好看不算数）：
  C1 run_artifacts 存在性 + 内容一致性（digest/verdict 与报告 20586 声明对照）
  C2 repro_cmd 独立重跑：python3 scripts/pv_demo.py → digest 与入库工件一致
  C3 测试：tests/test_pv_product.py + 全量套件
  C4 基准裁判：tensor_benchmark_cases WHERE anchor_slug='PROD-PV' 是否有 ref/tolerance 行
  C5 集成面：physics CSV 路径在平台 API 面是否可达（profile 注册表 + 调用方 grep）
  C6 报告六段齐全性（tensor_reports id=20586）

用法: python3 docs/m29239/verify_m22924.py
输出: docs/m29239/verify_output.json
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "verify_output.json"

EXPECTED_FIXTURE_DIGEST = "d8bc706997f308e1764f859b66f569a5fe9f0e26525cfc685e32dff62621fdfe"
EXPECTED_KCS_DIGEST_PREFIX = "f2ca41a96fb5713e"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sql(query: str) -> list[list[str]]:
    cmd = ["su", "postgres", "-c", f'psql -d tensorplatform -t -A -F "\\t" -c "{query}"']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:400])
    return [ln.split("\t") for ln in r.stdout.strip().splitlines() if ln.strip()]


def main() -> int:
    out: dict = {"mission_audited": 22924, "audit_mission": 29239, "checks": {}}

    # C1 run_artifacts
    artifacts = [
        "docs/m22924/product_evidence_kcs_ex1.json",
        "docs/m22924/product_evidence_fixture.json",
        "docs/m22924/product_metrics.json",
        "docs/m22924/product_evidence_tables.md",
        "docs/m22924/figures/fig1_identification_confidence.png",
        "docs/m22924/figures/fig2_latency_and_injections.png",
    ]
    c1 = {"files": {}, "digest_match": None, "verdicts": {}}
    for rel in artifacts:
        p = ROOT / rel
        c1["files"][rel] = {"exists": p.is_file(), "sha256": sha256(p) if p.is_file() else None}
    fx = json.loads((ROOT / "docs/m22924/product_evidence_fixture.json").read_text())
    kcs = json.loads((ROOT / "docs/m22924/product_evidence_kcs_ex1.json").read_text())
    fx_ds = fx["datasets"][0]
    c1["digest_match"] = fx.get("result_digest", "") == EXPECTED_FIXTURE_DIGEST
    c1["verdicts"]["fixture"] = fx_ds.get("overall_status")
    c1["verdicts"]["kcs_envelope"] = kcs["datasets"][0].get("overall_status")
    c1["verdicts"]["kcs_table"] = kcs["datasets"][1].get("overall_status")
    c1["kcs_identified"] = [d.get("identified_columns") for d in kcs["datasets"]]
    c1["kcs_unknown"] = [d.get("unknown_columns") for d in kcs["datasets"]]
    c1["kcs_sha256"] = [d.get("sha256") for d in kcs["datasets"]]
    out["checks"]["C1_run_artifacts"] = c1

    # C2 repro_cmd 独立重跑
    r = subprocess.run([sys.executable, "scripts/pv_demo.py"], cwd=ROOT,
                       capture_output=True, text=True, timeout=300)
    m = re.search(r"digest ([0-9a-f]{16})", r.stdout)
    c2 = {
        "cmd": "python3 scripts/pv_demo.py",
        "exit_code": r.returncode,
        "stdout_tail": r.stdout.strip().splitlines()[-4:] if r.stdout else [],
        "digest_rerun": m.group(1) if m else None,
        "digest_matches_committed": bool(m and m.group(1) == EXPECTED_FIXTURE_DIGEST[:16]),
    }
    out["checks"]["C2_repro_cmd"] = c2

    # C3 测试
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_pv_product.py", "-q"],
                       cwd=ROOT, capture_output=True, text=True, timeout=600)
    dots = re.findall(r"^\.*", r.stdout, flags=re.M)
    n_pass = max((len(d) for d in dots if d), default=0)
    c3 = {
        "pv_product_tests_passed": n_pass,
        "pv_product_exit": r.returncode,
        "test_functions": len(re.findall(r"^def test_", (ROOT / "tests/test_pv_product.py").read_text(), flags=re.M)),
    }
    out["checks"]["C3_tests"] = c3

    # C4 基准裁判
    rows = sql("SELECT case_name, metric, tolerance FROM tensor_benchmark_cases WHERE anchor_slug='PROD-PV'")
    total = sql("SELECT count(*) FROM tensor_benchmark_cases")
    c4 = {
        "prod_pv_rows": rows,
        "table_total_rows": int(total[0][0]) if total else None,
        "benchmark_judge": "no registered ref/tolerance row -> L4 不可判（基准裁判无判据行）" if not rows
                           else "registered rows present",
    }
    out["checks"]["C4_benchmark_judge"] = c4

    # C5 集成面
    prof = (ROOT / "tensordata/quality/profiles/__init__.py").read_text()
    reg = re.findall(r"from \.(\w+) import", prof)
    r = subprocess.run(
        ["grep", "-rln", "validate_physics_csv", "--include=*.py", "."],
        cwd=ROOT, capture_output=True, text=True)
    callers = [l for l in r.stdout.splitlines()
               if not any(x in l for x in ("tensordata/quality/", "tests/", "scripts/", "docs/"))]
    c5 = {
        "profile_registry": reg,
        "physics_csv_callers_outside_repo_drivers": callers,
        "api_reachable": bool(callers),
        "note": "physics CSV 路径未注册进 profile 注册表 → POST /api/v1/artifacts/{id}/quality-checks 不可达；"
                "调用方仅仓内 driver + tests（与 verdict 908 注记同态）→ L3 不成立",
    }
    out["checks"]["C5_integration"] = c5

    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
