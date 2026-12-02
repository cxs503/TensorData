INSERT INTO tensor_maturity_verdicts (repo, scope, mission_id, level, evidence, verdict_by) VALUES ('TensorData', 'm22924 PROD-PV', 29239, 2, $json${
  "impl_files": [
    "tensordata/quality/version.py:25-45 (PRODUCT_ID/PRODUCT_VERSION/REPORT_SCHEMA_VERSION/IDENTITY 产品身份单一真源)",
    "scripts/pv_demo.py:39-47,435-442 (identify+validate+injection driver：输入 CSV 目录→计算→report.json+result_digest)",
    "scripts/pv_product_metrics.py:51-55,146 (子进程 wall/CPU 计时 + 平台账本查询)",
    "docs/CHANGELOG.md + docs/validators/PHYSICS_VALIDATOR_QUICKSTART.md + examples/pv-demo/README.md + examples/pv-demo/demo-resistance.csv (产品面：版本/上手文档/自带合成输入)"
  ],
  "entry": "python3 scripts/pv_demo.py (自带合成件，零私有数据) → artifacts/pv-demo/<ts>/report.json + result_digest；真实数据腿 --input-dir <KCS EX1 目录> --tables <out.md>",
  "run_artifacts": [
    "docs/m22924/product_evidence_kcs_ex1.json (2 文件 passed，12+17=29/29 列识别，0 未知列，result_digest f2ca41a96fb5713e…，输入 sha256 c6b14731…/9126738f… 与报告指纹一致)",
    "docs/m22924/product_evidence_fixture.json (fixture passed，result_digest d8bc706997f308e1764f859b66f569a5fe9f0e26525cfc685e32dff62621fdfe)",
    "docs/m22924/product_metrics.json (n=5：fixture wall 中位 0.134s / 真实 2 文件 0.176s，deterministic=true，unique digest 1 个)",
    "docs/m22924/product_evidence_tables.md",
    "docs/m22924/figures/fig1_identification_confidence.png (1540x560 PNG)",
    "docs/m22924/figures/fig2_latency_and_injections.png (1680x560 PNG)"
  ],
  "tests": "tests/test_pv_product.py 5/5 passed（test_product_version_is_single_source / test_changelog_documents_the_shipped_version / test_demo_passes_fixture_and_is_deterministic / test_demo_injection_sensitivity_is_measured_not_claimed / test_unknown_rate_gate_is_a_ratio_not_a_column_rule）；全量套件 101/101 passed（2026-12-02 于 origin/main 7666e97 独立复跑）",
  "integration_callers": "仅仓内 driver + tests：scripts/pv_demo.py:39-47、scripts/pv_pilot_ex1_kcs.py:42-54、tests/test_pv_product.py:11-12；平台 API 面不可达——tensordata/quality/profiles/__init__.py 仅注册 GENERAL/TABULAR，POST /api/v1/artifacts/{id}/quality-checks (tensordata/main.py:237) 到不了 physics CSV 路径 → L3 不成立（与 verdict 908 的 integration_callers_note 同态）",
  "benchmark": "none：SELECT case_name,metric,tolerance FROM tensor_benchmark_cases WHERE anchor_slug='PROD-PV' 返回 0 行（全表 190 行，无 PROD/PV/VALIDAT 锚）→ 基准裁判无 ref/tolerance 判据行，L4 不可判。报告 §⑥ 的数值（密度闭包 4.437e-16/6.655e-16、Pe=Rt·V 0.0、V_kn↔V_ms 8.639e-07）是输入数据内部自洽性，非对注册参考值的比较；EFD 模型精度报告自声明 out-of-scope（'无法判定'）",
  "repro_cmd": "cd <TensorData worktree @ origin/main> && python3 scripts/pv_demo.py —— 2026-12-02 独立重跑：exit 0，verdict=passed，identified=8/8，unknown=0，baseline=failed（对照臂），injections 4/5，digest d8bc706997f308e1 == 入库 product_evidence_fixture.json result_digest 前 16 位",
  "external_anchor": "NONE for validator accuracy：场景=数据质量验收，无拖曳水池(EFD)基准在范围内（报告 §⑤.5/§⑥ 显式声明）；唯一锚状比较（Holtrop 湿表面积 S，-3.35%）属于输入数据而非验证器（verdict 908 同记）",
  "level_reason": "L2：真代码 input→compute→output（pv_demo.py/pv_product_metrics.py/version.py），5/5 产品测试 + 101/101 全量复跑绿，run_artifacts 已提交 origin/main（PR #12，merge 503d10b）且内容与报告 20586 一致，repro_cmd 独立重跑 digest 吻合。NOT L3：physics CSV 路径未注册进 profile 注册表，API 面不可达，调用方仅仓内 driver+tests。NOT L4：tensor_benchmark_cases 无 PROD-PV 行，无外部精度锚。NOT L5：无科研级新结果。",
  "findings": {
    "F1_no_benchmark_case": "tensor_benchmark_cases 无 PROD-PV 行 → L4 无法正式裁定；建议补注册 recompute 锚（如自带 fixture 上的密度闭包/Pe=Rt·V 恒等式，ref=构造值，tolerance=1e-9 级）供后续审计。",
    "F2_test_count_discrepancy": "mission 自述 'tests/test_pv_product.py 6 项'，实际文件含 5 个测试函数（5 passed）；自述计数小偏差，不影响通过判定。",
    "F3_real_data_leg": "KCS EX1 真实数据腿需 internal_consent 数据（仓内仅指纹 sha256 c6b14731…/9126738f…）；自带 fixture 腿任何第三方可零私有数据复跑；报告 §⑧ 已如实声明。"
  },
  "report": "tensor_reports id=20586（六段齐全：①案例介绍 ②怎么做的 ③计算结果 ④结果图 ⑤注意点 ⑥误差判定，另 ⑦三层区分 ⑧证据与复现；2 张内嵌图）",
  "merged": "PR #12 (m22924) 已并入 origin/main（merge 503d10b）；本审计在 origin/main 7666e97 上执行",
  "audit_trail": "docs/m29239/verify_m22924.py + docs/m29239/verify_output.json（C1-C5 独立复算）"
}
$json$::jsonb, 'board-audit') ON CONFLICT (repo, scope, verdict_by) DO UPDATE SET level=EXCLUDED.level, evidence=EXCLUDED.evidence, mission_id=EXCLUDED.mission_id RETURNING id, gate_state;
