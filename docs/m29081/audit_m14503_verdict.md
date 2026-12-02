# m29081 交差审计：m14503（AUDIT-ASSET-12REPO · TensorData 质量审计 A+B）

审计人：board-audit（m29081）· 2026-12-02 · 基准裁判=tensor_benchmark_cases + 独立代码复核

## 结论（一句话）

m14503 的审计分析真实、代码级论断经独立复核全部成立，但**验收三件套断裂**：
run_artifacts 全部丢失（19 文件被门禁滤出仓 + 工作树已回收）、锚点
`AUDIT-ASSET-12REPO` 在 tensor_benchmark_cases 中 **0 行**、repro_cmd 不可执行
→ 判 **L1**（非报告自述的 L4 式可复现基准验证），verdict 已落表
（tensor_maturity_verdicts id=942, level=1, verdict_by=board-audit），
maturity_gate 将按达标判断方案自动裁定（预期 gate_level≤1 → 开返修轮）。

## 验收三件套逐项核验

| 件 | 报告声称 | 实测（2026-12-02） | 判定 |
|---|---|---|---|
| run_artifacts | artifacts/audit_runtime_m14503.py/.json、audit_engine_probe_m14503.py/.json、repro_upload_race.py、audit_race_m14503.json、audit_sdk_live_m14503.py/.json、make_figures_m14503.py、fig1-5、verdicts_m14503.json | 仓内 `git ls-files` 0 命中；合并提交 e697450 注明「19 个文件被门禁滤除」；m14503 工作树已回收；`find /root/tp-agent -name '*m14503*'` = 0 | **缺失** |
| benchmark ref vs got | 报告③/⑥表：oracle CSV 统计全等、8.65MB sha256=hashlib、20 万行重复 199000、canonical digest 复算一致 | `SELECT case_name,metric,tolerance FROM tensor_benchmark_cases WHERE anchor_slug='AUDIT-ASSET-12REPO'` = **0 行**（全表 169 行，其他锚点存在）→ 基准裁判无案可裁，got 数值不可由基准表核验（unverifiable，非 failed） | **无基准案** |
| repro_cmd | `python artifacts/audit_runtime_m14503.py` 等 4 条 | 脚本不在仓、不在盘 → 不可执行 | **不可执行** |

## 独立复核（对当前 main，非自述）

| 报告论断 | 复核方式 | 结果 |
|---|---|---|
| P1 闸门只比 DB 元数据 sha256、不重算字节 | 读 tensordata/main.py:378（`latest_quality.artifact_sha256 != artifact.sha256`） | 成立 |
| P2 权利闸门只拦 prohibited | 读 tensordata/main.py:360 | 成立 |
| P3 并发上传无 IntegrityError 处理 | `grep IntegrityError tensordata/main.py` = 0 命中 | 成立 |
| P5 SDK 无下载方法 | `grep download tensordata/client.py` = 0 命中 | 成立 |
| 测试套件 29 passed（审计时点 fe09270） | 重跑 `TENSORDATA_API_KEY=ci-test-key pytest -p no:warnings` | **101 passed**（后续单 m17253/m22061/m22510/m22924 扩充了套件；审计时点 29 项无法逐一对账，但当前全绿） |
| scientific-profiles 零实现（L0） | 审计时点 registry 仅 general/tabular；当前 main 已由 m17253 增 hull_mesh（registry.py:53） | 审计时点论断成立；代码已演进，file:line 指针部分过期 |

## 判级依据（L0-L5）

- L4（完整算例+误差分析+**可复现**）：不成立——可复现性断裂（工件丢失+无基准案+repro 不可执行）。
- L2（独立功能实现：真代码输入→计算→输出）：不成立——审计 harness 代码已不存在于任何可验证位置。
- **L1（数学/单元验证）：成立**——审计的技术论断（缺陷机理、能力判级）在代码/单元层面可独立复核且全部成立；持久实质=已验证的审计文档（audit_report.md，156 行，commit e697450）+ 11 条 DB verdict（ids 60-70）+ 平台报告 13560。
- 附百页报告不改变级别：级别=功能实质。

## 落表

```sql
INSERT INTO tensor_maturity_verdicts (repo, scope, mission_id, level, evidence, verdict_by)
VALUES ('TensorData', 'm14503 AUDIT-ASSET-12REPO', 29081, 1, '<verdict_m14503.json>', 'board-audit');
-- → id=942, gate_state=pending（maturity_gate 周期 30min 自动裁定）
```

evidence 键：impl_files=TensorData/audit_report.md；entry=none；run_artifacts=MISSING（明细见 JSON）；
tests=6 个测试文件（重跑 101 passed）；integration_callers=verdicts 60-70 + 报告 13560；
benchmark=0 行（无基准案）；repro_cmd=NOT EXECUTABLE；external_anchor=AUDIT-ASSET-12REPO。

## 返修建议（若 gate 开返修轮）

1. 审计 harness 4 脚本 + 4 JSON 工件重新提交入仓（artifacts/ 或 docs/m14503/），恢复 repro_cmd 可执行；
2. 为锚点 AUDIT-ASSET-12REPO 在 tensor_benchmark_cases 注册基准案（oracle CSV 统计 / sha256 / 重复计数 / canonical digest，含 tolerance），使 got 数值可被基准裁判核验；
3. 原 11 条 verdict 的 evidence 指针改指仓内工件路径。
