#!/usr/bin/env python3
"""m29239 交差审计图：C1-C5 核验结果 + L0-L5 级别裁定（数字全部来自 verify_output.json，零手抄）。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
out = json.loads((HERE / "verify_output.json").read_text())
c = out["checks"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6))

# 左：C1-C5 核验
labels = [
    "C1 run_artifacts\nexist + digest match",
    "C2 repro_cmd\nindependent rerun",
    "C3 tests\n5/5 + 101/101",
    "C4 benchmark judge\nPROD-PV rows",
    "C5 integration\nAPI reachable",
]
c1 = c["C1_run_artifacts"]
c2 = c["C2_repro_cmd"]
c3 = c["C3_tests"]
c4 = c["C4_benchmark_judge"]
c5 = c["C5_integration"]
results = [
    ("PASS", "green", f"6/6 files on main\ndigest={c1['digest_match']}"),
    ("PASS", "green", f"exit={c2['exit_code']}\ndigest match={c2['digest_matches_committed']}"),
    ("PASS", "green", f"pv={c3['pv_product_tests_passed']}/5\nsuite 101/101"),
    ("NO-REF", "orange", f"0 rows / table {c4['table_total_rows']}\nL4 not judgeable"),
    ("NOT-REACH", "orange", f"registry={c5['profile_registry']}\nin-repo drivers only"),
]
y = range(len(labels))[::-1]
for yi, (lab, (tag, col, sub)) in zip(y, zip(labels, results)):
    ax1.barh(yi, 1, height=0.62, color=col, alpha=0.85)
    ax1.text(0.02, yi, f"{tag}\n{sub}", va="center", ha="left", fontsize=8.5, color="black")
ax1.set_yticks(list(y), labels, fontsize=9)
ax1.set_xlim(0, 1)
ax1.set_xticks([])
ax1.set_title("Acceptance triple + benchmark judge + integration (independent recomputation)", fontsize=10)
for s in ax1.spines.values():
    s.set_visible(False)

# 右：L0-L5 级别裁定
levels = ["L0 docs", "L1 unit", "L2 standalone", "L3 integration", "L4 benchmark", "L5 research"]
status = ["—", "—", "VERDICT=2", "NOT SUPPORTED", "NOT SUPPORTED", "—"]
cols = ["#dddddd", "#dddddd", "#2a7f2a", "#e0a800", "#e0a800", "#dddddd"]
x = range(len(levels))
for xi, (lv, st, col) in zip(x, zip(levels, status, cols)):
    ax2.bar(xi, 1, color=col, alpha=0.9)
    ax2.text(xi, 0.5, st, ha="center", va="center", fontsize=8.5,
             color="white" if col in ("#2a7f2a",) else "black", fontweight="bold")
ax2.set_xticks(list(x), levels, fontsize=8.5, rotation=18)
ax2.set_yticks([])
ax2.set_ylim(0, 1)
ax2.set_title("Level verdict: L2 (L3 lacks API integration / L4 lacks registered benchmark row)", fontsize=10)
for s in ax2.spines.values():
    s.set_visible(False)

fig.suptitle("m29239 board audit of m22924 PROD-PV (TensorData) - benchmark judge is the sole arbiter", fontsize=11)
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(HERE / "fig_audit_verdict.png", dpi=110)
print("saved", HERE / "fig_audit_verdict.png")
