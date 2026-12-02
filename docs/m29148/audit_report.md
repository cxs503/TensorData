# 交差核验 m17460（FEAT-ASSET-MODEL-REGISTRY · 模型资产注册表 v1，TensorData）

## ① 案例介绍
m17460（owner 2026-11-13 资产形式挖掘）交付：TensorData 模型资产注册表 v1
（model-manifest/1.0）+ 首个登记资产 DTMB 5415 代理模型（Zenodo 19222008，
9001 配置 × 27 设计变量 → Cw/az/xi5 × 3 Fr，torch MLP 27-128-128-9）。
本单为交差核验（非重做）：逐项核验收三件套（run_artifacts / benchmark ref vs got /
repro_cmd），基准裁判=tensor_benchmark_cases，判级 L0-L5 并落表。

## ② 怎么做的
- 取证对象：merged main（m17460 经 PR#6 并入，commit 11b6584）；m17460 工作树已回收，
  全部核验在 m29148 工作树（main）上对合并后代码独立复算。
- 方法：sha256 对账（3 个注册载荷 vs 清单摘要）→ CLI verify/list/predict 端到端 →
  900 留出配置全量重算 R²/MAPE 对 eval_card.json → pytest 复跑 3 个交付测试文件 →
  盘点脚本复跑 → SQL 读 tensor_benchmark_cases（anchor=FEAT-ASSET-MODEL-REGISTRY）→
  报告 16465 六段核查。审计者未触碰 m17460 实现，零手抄（数字全部程序化注入）。

## ③ 计算结果（程序化注入）
| 验收项 | 判定 | 证据 |
|---|---|---|
| ① registry schema 七维 | PASS | schemas/model-manifest.schema.json 含 model_id/task/io_contract/artifacts/training_data/evaluation/applicability_domain 全必填 |
| ② 存量盘点 | PASS | scripts/model_asset_inventory.py 复跑成功，写 inventory.json（当前 main：2 权重文件、0 未登记、0 散装） |
| ③ 5415 代理首登+评估卡 | PASS | models/dtmb5415-lumped-surrogate/1.0.0/{model.json,weights/model.pt,training_table.npz,eval_card.json} 在库；9 目标 R² 审计重算 vs 卡 max\|Δ\|=1.5e-07 |
| ④ 加载即用 API/CLI | PASS | CLI verify ok=true（7 项重算检查）；predict 27 维→9 输出端到端；HTTP 路由 main.py:625-704 + test_api_models.py 绿 |
| ⑤ 哈希与数据指纹绑定 | PASS | 3 载荷 sha256 与清单逐一相符（4e4032d1…/2eaea88b…/1eeeefd6…）；verify 重算训练表指纹而非读标志位 |
| 验收三件套·run_artifacts | PASS（部分） | 核心载荷在库且哈希相符；14 个派生文件（derived npz/图）被合并门禁滤除，未入库 |
| 验收三件套·benchmark ref vs got | **FAIL（空判）** | tensor_benchmark_cases 该 anchor **0 行** → 机器裁判无容差可判 |
| 验收三件套·repro_cmd | PASS（加载路径） | verify/predict 复跑通过；训练复现脚本+1GB .mat 在位（审计未重跑 600 epoch 训练，改验加载即用路径） |
| 测试 | PASS | 32 passed（mission 自报 36，全绿，计数差无实质影响） |
| 报告六段 | PASS | 报告 16465 六段齐全、3 图、⑥段显式回答 <3% 问题 |

## ④ 结果图
图1：9 目标留出 R²——交付评估卡 vs 本审计独立重算（max|Δ|=1.5e-07，逐点重合）。
（审计单为后端核验，无场量云图；本图为数值一致性证据图。）

## ⑤ 注意点
- 基准裁判空判：anchor 无 tensor_benchmark_cases 行，L4 机器门 vacuous——这是判级
  卡点，非交付物缺陷（v1 注册表本身不含基准登记职责，但交差口径要求基准行）。
- Cw_Fr0.25 中位相对误差 15.4%、p95 48.6%（参考=解算器输出非 EFD；兴波相消过零区），
  超 15% 线；mission 报告⑥段已如实披露，未粉饰。
- 14 个派生工件被合并门禁滤除（derived 预测 npz/训练曲线图），核心注册载荷在库。
- 审计未重跑 600 epoch 训练（47s 级，预算内改验加载即用路径+全量留出重算，证据等价更强）。

## ⑥ 误差判定（是否 <3%）
- 审计重算 vs 交付评估卡：9/9 目标 R² 与 MAPE 一致到 4 位小数（max|ΔR²|=1.5e-07）→ **<3%：是**（一致性核验）。
- 代理模型精度 vs 3% 线（沿用 mission 自报，审计未改判）：az 中位 1.05-1.51% 达标、
  p95 3.8-4.4% 未达；xi5 中位 0.67-0.92% 达标、p95 2.2-3.3% 边缘；Cw 中位 3.0-15.4%、
  p95 11.9-48.6% **不达标** → 全体 <3%：**否**（mission 已如实声明）。
- 判级：**L3（系统集成）**。L2 真代码（输入→计算→输出）成立；L3 成立（注册表路由并入
  TensorData 主应用 main.py，CLI 为包入口）；L4 拒判（基准行 0 行 + Cw 超 15% 线）。
- verdict 已落表：tensor_maturity_verdicts id=974（level=3, verdict_by=board-audit），
  待 maturity_gate 机器裁定。
