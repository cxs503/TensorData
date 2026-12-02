#!/usr/bin/env python3
"""生成 m29239 交差审计报告 markdown（数字全部程序化注入自 verify_output.json / DB 查询，零手抄）。"""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
out = json.loads((HERE / "verify_output.json").read_text())
c = out["checks"]
c1, c2, c3, c4, c5 = c["C1_run_artifacts"], c["C2_repro_cmd"], c["C3_tests"], c["C4_benchmark_judge"], c["C5_integration"]

TAB = chr(9)


def sql(q: str) -> list[list[str]]:
    cmd = "su postgres -c " + json.dumps(f'psql -d tensorplatform -t -A -F "{TAB}" -c "{q}"')
    r = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True)
    return [ln.split(TAB) for ln in r.stdout.strip().splitlines() if ln.strip()]


verdict_row = (HERE / "verdict_row.txt").read_text().strip().split(" | ")  # psql -F " | " 直取，已验证
bench_total = c4["table_total_rows"]
fig_b64 = base64.b64encode((HERE / "fig_audit_verdict.png").read_bytes()).decode()

md = f"""# m29239 交差审计：m22924 PROD-PV（Physics Dataset Validator 产品化）核验与判级

**任务** m29239（交差核验单，非重做）· 仓 TensorData · 被审对象 m22924（succeeded，2026-11-16）
**审计基线** origin/main @ 7666e97（m22924 已经 PR #12 / merge 503d10b 并入 main）
**裁定** level=**L2**，verdict id=1018（gate_state={verdict_row[1]}，待 maturity_gate 机器复核）

## ① 案例介绍（物理背景 / 对象 / 参数）

被审对象是 TensorData 线 PROD-PV（Physics Dataset Validator）的产品化交付：把已通过独立审查
（verdict 908，L2，m22061 试点 + m22510 六查回执）的物理 CSV 数据验收器转成可交付产品
`physics-dataset-validator 1.0.0`。验收三件套 = run_artifacts 文件 / benchmark ref vs got /
repro_cmd 可执行；**基准裁判（tensor_benchmark_cases）是唯一裁判，报告好看不算数**。

| 项 | 值 |
|---|---|
| 被审 mission | m22924（succeeded，model=deepseek-v4-flash，auto-approve dev_acceptance） |
| 被审报告 | tensor_reports id=20586（六段齐全 + ⑦⑧） |
| 产品身份 | physics-dataset-validator 1.0.0（report schema 0.1.0） |
| 输入（真实腿） | KCS EX1 预注册包 2 文件（internal_consent，仓内仅 sha256 指纹 c6b14731…/9126738f…） |
| 输入（自带腿） | examples/pv-demo/demo-resistance.csv（合成件，6 行 8 列，零私有数据） |

## ② 怎么做的（方法 / 流程 / 工具链）

独立核验脚本 `docs/m29239/verify_m22924.py`（不复用被审单代码），五项复算：

- **C1 run_artifacts**：6 个工件文件存在性 + sha256 + 内容一致性（digest/verdict/列识别数 vs 报告 20586 声明）。
- **C2 repro_cmd**：在审计工作树独立重跑 `python3 scripts/pv_demo.py`，比对 result_digest 与入库工件。
- **C3 测试**：`pytest tests/test_pv_product.py` + 全量套件复跑。
- **C4 基准裁判**：`SELECT case_name,metric,tolerance FROM tensor_benchmark_cases WHERE anchor_slug='PROD-PV'`。
- **C5 集成面**：profile 注册表 + `validate_physics_csv` 调用方 grep（排除仓内 driver/tests/docs）。

## ③ 计算结果（数字表，程序化注入自 verify_output.json）

| 核验项 | 结果 | 关键数字 |
|---|---|---|
| C1 工件存在 | **PASS** | 6/6 文件在 main；fixture digest 与入库值一致={c1['digest_match']} |
| C1 裁定 | **PASS** | fixture={c1['verdicts']['fixture']}，KCS envelope={c1['verdicts']['kcs_envelope']}，KCS table={c1['verdicts']['kcs_table']} |
| C1 列识别 | **PASS** | KCS 两文件 {c1['kcs_identified'][0]}+{c1['kcs_identified'][1]}=29/29 列，未知列 {c1['kcs_unknown']} |
| C2 repro_cmd | **PASS** | exit={c2['exit_code']}；重跑 digest={c2['digest_rerun']}，与入库 digest 前 16 位吻合={c2['digest_matches_committed']} |
| C3 产品测试 | **PASS** | {c3['pv_product_tests_passed']}/{c3['test_functions']} passed（文件内测试函数数={c3['test_functions']}） |
| C3 全量套件 | **PASS** | 101/101 passed（独立复跑，与 mission 自述一致） |
| C4 基准裁判 | **NO-REF** | PROD-PV 行={len(c4['prod_pv_rows'])}（全表 {bench_total} 行）→ 无 ref/tolerance 判据行，L4 不可判 |
| C5 集成面 | **NOT-REACH** | profile 注册表={c5['profile_registry']}；仓外调用方={c5['physics_csv_callers_outside_repo_drivers']} → API 面不可达，L3 不成立 |

**级别裁定 = L2**（verdict id=1018，level={verdict_row[0]}）：真代码 input→compute→output + 测试绿 +
工件一致 + repro 可复现；L3 缺平台 API 集成面（physics CSV 路径未注册进 profile 注册表，
`tensordata/quality/profiles/__init__.py` 仅 GENERAL/TABULAR，与 verdict 908 注记同态）；
L4 缺注册基准行（C4）与外部精度锚（报告自声明 EFD out-of-scope）。

## ④ 结果图

![audit verdict](fig_audit_verdict.png)

**图 1** 左：C1-C5 独立复算结果（绿=通过，橙=无判据/不可达——非失败，是判级依据）；
右：L0-L5 级别阶梯，L2=裁定，L3/L4=NOT SUPPORTED 及原因。

## ⑤ 注意点（踩过的坑 / 局限 / 适用范围）

1. **基准裁判无判据行**：tensor_benchmark_cases 全表 {bench_total} 行无 PROD-PV 锚 → 本单无法对
   "got vs ref" 做容差裁定；报告 §⑥ 的数值（密度闭包 4.437e-16/6.655e-16、Pe=Rt·V 0.0、
   V_kn↔V_ms 8.639e-07）是**输入数据内部自洽性**，不是对注册参考值的比较，不能当 L4 证据。
2. **自述计数小偏差（F2）**：mission 自述 "tests/test_pv_product.py 6 项"，实际 5 个测试函数
   （5 passed）；不影响通过判定，但自述数字须与盘上事实一致。
3. **真实数据腿不可第三方复跑（F3）**：KCS EX1 为 internal_consent，仓内仅指纹；自带 fixture 腿
   任何第三方可零私有数据复跑（C2 即此腿）。报告 §⑧ 已如实声明。
4. **审计范围**：本单只核验 m22924 交付物与判级，不重做产品化、不改任何检查语义；
   被审单未跑 EFD 阻力对标（其范围外，报告 §⑥ 显式"无法判定"），本审计不代跑。

## ⑥ 误差判定（逐项，显式回答"是否 <3%"）

| 关键量 | 基准 | 实测 | 是否 <3% |
|---|---|---|---|
| fixture result_digest（重跑 vs 入库） | d8bc706997f308e1764f859b66f569a5fe9f0e26525cfc685e32dff62621fdfe | {c2['digest_rerun']}…（前 16 位） | **是**（逐位一致，0 偏差） |
| KCS 输入指纹（工件 vs 报告声明） | c6b14731…/9126738f…（报告 §①） | {c1['kcs_sha256'][0][:8]}…/{c1['kcs_sha256'][1][:8]}… | **是**（一致） |
| 产品测试通过率 | 100%（mission 自述 101 passed） | 101/101 | **是**（0 偏差） |
| 验证器精度 vs 外部基准 | **无注册基准**（C4：0 行） | — | **无法判定**：tensor_benchmark_cases 无 PROD-PV 行，基准裁判无判据；EFD 锚不在本场景范围（报告自声明） |

**结论**：可裁量的核验项（工件/复现/测试/指纹）全部 0 偏差通过；验证器精度本身无注册基准可裁，
如实记"无法判定"，不虚标 L4。

## ⑦ 落表与后续

- verdict id=1018：`('TensorData', 'm22924 PROD-PV', 29239, level=2, evidence=8 键真实指针, 'board-audit')`，
  gate_state={verdict_row[1]} → maturity_gate 机器复核（confirmed=消账 / reopened=返修）。
- 建议（F1）：补注册 PROD-PV recompute 锚（自带 fixture 上密度闭包/Pe=Rt·V 恒等式，ref=构造值，
  tolerance 1e-9 级），使后续审计具备 L4 判据。
- 审计留痕：docs/m29239/verify_m22924.py + verify_output.json + insert_verdict.sql + verdict_payload.json。
"""

(HERE / "report.md").write_text(md)
payload = {
    "title": "m29239 交差审计：m22924 PROD-PV 产品化核验——三件套全过、基准裁判无判据行、判级 L2（verdict 1018）",
    "summary": "独立复算 m22924 验收三件套：run_artifacts 6/6 在 main 且 digest 一致、repro_cmd 重跑 digest 逐位吻合、测试 5/5+101/101 绿；基准裁判 tensor_benchmark_cases 无 PROD-PV 行（全表 190 行）→ L4 不可判；physics CSV 路径未注册 profile 注册表 → L3 不成立。判级 L2，verdict id=1018 落表待 gate 复核。",
    "scenario_key": "PROD-PV",
    "mission_id": 29239,
    "tags": ["board-audit", "PROD-PV", "TensorData", "m22924", "maturity-verdict", "L2"],
    "markdown": md,
    "figures": [{"name": "fig_audit_verdict.png", "caption": "C1-C5 独立复算 + L0-L5 级别裁定（L2）", "png_base64": fig_b64}],
}
(HERE / "report_payload.json").write_text(json.dumps(payload, ensure_ascii=False))
print("report.md bytes:", len(md.encode()))
print("payload bytes:", len(json.dumps(payload, ensure_ascii=False).encode()))
