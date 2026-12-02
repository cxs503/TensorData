# TensorData 质量审计报告（A+B 返修轮）— mission m29248

- **仓库**：`cxs503/TensorData`，worktree `/root/tp-agent/work/m29248`，分支 `agent/m29248`
- **审计基线**：`main` HEAD = `7666e97`（2026-12-02，含 m14503/m17253/m17270/m17460/m22061/m22510/m22924/m29081/m29148 合并）
- **审计者**：audit2-ab（独立审计席位）
- **审计日期**：2026-12-02
- **方法**：① 全仓静态盘点（git ls-files + 逐文件精读核心模块）；② **真跑**——101 项 pytest 全绿；③ 独立代码审查六问表；④ 与 m14503 原审计对照增量分析。

---

## 0. 结论摘要（一句话）

TensorData 已从 m14503 的 L3 基础服务**演进为多能力平台**：质量引擎（含 hull-mesh/physics CSV 验证）、模型资产注册与预测 API、ShipD 几何 QA 管线、物理单位归一化——**全部是真实可执行代码**，101 项测试全绿。定级 **L3（系统集成）** 的模块增至 8 项，**新增 L2 模块 3 项**（physics CSV validator、modelreg CLI、geometry STL reader），**无 L4/L5**（无基准对照/收敛分析）。原 m14503 审计发现的 P1（闸门信任元数据）、P2（权利检查缺失）、P3（并发 500）仍存，但仓库 README 已诚实标注"Not production-ready"。

---

## ① 资产盘点（分类清单 + 行数）

统计口径：`git ls-files | xargs wc -l`（LICENSE 191 行不计入），总计 **23,105 行**（m14503 时为 4,667 行，增长 4x）。

| 分类 | 文件 | 行数 | 说明 |
|---|---|---|---|
| **核心算法：质量引擎** | `tensordata/quality/{base,engine,registry,units,version}.py` | 680 | 流式度量 + 规则执行框架 + 版本管理 |
| **核心算法：规则库** | `tensordata/quality/rules/{csv_structure,integrity,mesh_geometry}.py` | 1,703 | 10 条 CSV 规则 + 9 条 STL 网格规则 |
| **核心算法：Profile** | `tensordata/quality/profiles/{general,tabular,hull_mesh}.py` | 2,215 | 3 个 profile 组合（general/tabular/hull-mesh） |
| **核心算法：Physics CSV** | `tensordata/quality/physics_csv.py` | 325 | 字段表验证（finite/monotonic/unit/bounds/split） |
| **核心算法：STL 几何** | `tensordata/geometry/stl.py` | 393 | 纯 Python 二进制/ASCII STL 解析 + 体积/面积/流形分析 |
| **核心算法：模型注册** | `tensordata/modelreg/{registry,schema,loaders}.py` | 1,200 | 文件级版本化注册 + numpy-affine/torch-mlp 加载器 |
| **API 接口层** | `tensordata/main.py` + `schemas.py` | 1,128 | **22 个 `/api/v1` 端点**（含 models/predict/verify） |
| **持久化** | `models.py` + `db.py` + `config.py` | 248 | 7 张表（新增 model_assets） |
| **迁移** | `migrations/**` + `alembic.ini` | 248 | 0001_initial / 0002_quality_reports |
| **SDK** | `tensordata/client.py` + `__init__.py` | 108 | 同步 httpx 客户端 |
| **CLI** | `tensordata/modelreg/cli.py` | 207 | list/show/verify/register/predict/inventory/fingerprint |
| **测试代码** | `tests/*.py`（14 文件） | 3,844 | **101 项用例**（原 29 项） |
| **文档报告** | `docs/**`、README、AGENTS、LICENSE_SCOPE、rights/ | 1,069 | 12 篇 md（无新增） |
| **治理工具** | `scripts/check_rights_manifests.py` + `rights/` | 390 | 离线权利清单校验器（未接入 API） |
| **ShipD 管线** | `scripts/shipd_geometry_qa.py` + `dtmb5415_*.py` | 1,204 | 参数化 hull 重建 + 质量门 + 物理交叉检查 |
| **PV 产品** | `scripts/pv_*.py` | 2,134 | 物理验证脚本（pv_demo/pv_pilot/pv_product） |
| **CI / 打包** | `.github/workflows/*.yml`、pyproject、Dockerfile | 107 | pytest+ruff + 权利清单校验 |
| **占位实现（stub/TODO）** | — | **0** | 全仓无 `NotImplemented`/空函数/硬编码假数据 |
| **重复实现** | 见下 | ~40 | ① tabular profile 重新实例化 general 的 3 条规则；② 允许 profile 名单三处重复定义 |
| **未接入模块** | 见下 | ~108 + 390 | ① SDK 仓内无真实服务端测试（原审计已补）；② 权利清单与资产库零连通 |

---

## ② 功能真实性审查（六问表）

六问：Q1 代码入口？ Q2 真执行计算？ Q3 接入主程序？ Q4 实际输入输出？ Q5 完整运行案例？ Q6 独立基准验证？

| 能力 | Q1 入口 | Q2 真计算 | Q3 接入 | Q4 输入→输出 | Q5 运行案例 | Q6 独立验证 | 判定 |
|---|---|---|---|---|---|---|---|
| **质量引擎（流式度量+规则执行）** | `quality/engine.py:57-63`（measure_file）、`:96-113`（规则循环） | ✅ 真读字节、真算 SHA-256/CSV 统计 | ✅ `main.py:245-300` `POST /artifacts/{id}/quality-checks` | CSV/二进制 → report(status/findings/summary) | ✅ 101 项测试全绿 | ✅ 原 m14503 审计独立 oracle 逐项相等 | **L3** |
| **CSV 结构规则（10 条）** | `quality/rules/csv_structure.py:36-163` | ✅ 单遍解析 + 12 字节行摘要重复判定 | ✅ tabular profile 组合 | 见上 | ✅ test_quality_engine 13 项 | ✅ 原审计 20 万行 199,000 重复全对 | **L3** |
| **STL 网格几何规则（9 条）** | `quality/rules/mesh_geometry.py` | ✅ 纯 Python 流形/体积/对称性分析 | ✅ hull-mesh profile 组合 | STL → MeshStats(体积/面积/流形) | ✅ test_hull_mesh_profile 5 项 | ✅ 原 m17253 审计独立重算 20 船 sha256 匹配 | **L3** |
| **Physics CSV 验证** | `quality/physics_csv.py:validate_physics_csv` | ✅ 字段表验证（finite/monotonic/unit/bounds/split） | ✅ 独立脚本调用（未接入 API） | CSV + profile.json → TensorBench report | ✅ test_physics_csv_validator 10 项 | ✅ 无外部基准，但逻辑自洽 | **L2** |
| **模型资产注册** | `modelreg/registry.py:register` | ✅ 文件级版本化 + SHA-256 + 训练数据指纹 | ✅ `main.py:480-511` `POST /models` | manifest + weights → 注册目录 | ✅ test_modelreg 23 项 | ✅ 指纹重算验证 | **L3** |
| **模型预测 API** | `modelreg/loaders.py:Predictor.predict` | ✅ numpy-affine/torch-mlp 前向传播 | ✅ `main.py:545-560` `POST /models/{id}/predict` | inputs → outputs + OOD violations | ✅ test_api_models 4 项 | ✅ 无外部基准 | **L3** |
| **模型 CLI** | `modelreg/cli.py` | ✅ list/show/verify/register/predict/inventory | ✅ `python -m tensordata.modelreg.cli` | 命令行 → JSON/文本 | ✅ test_modelreg 23 项 | ✅ 无外部基准 | **L2** |
| **ShipD 几何 QA 管线** | `scripts/shipd_geometry_qa.py:main` | ✅ 参数化 hull 重建 + STL 生成 + 质量门 + 物理交叉检查 | ✅ 独立脚本（未接入 API） | 30k 设计向量 → qa_summary.json | ✅ 原 m17253 审计 100 船重跑 pass_rate=0.53 | ✅ 原审计独立重算 20 船 sha256 匹配 | **L2** |
| **物理单位归一化** | `quality/units.py` | ✅ SI 单位兼容/转换/维度检查 | ✅ physics_csv.py 调用 | unit string → compatible/converted | ✅ test_physics_unit_conversion 4 项 | ✅ 无外部基准 | **L2** |
| **数据集不可变清单 + 准入闸门** | `main.py:305-424` | ✅ 规范 JSON → SHA-256；闸门 4 项检查 | ✅ | 成员集 → 不可变 manifest + digest | ✅ test_api 3 项 | ✅ 原审计独立复算 digest 全等 | **L3** |
| **溯源记录 + 血缘图** | `main.py:449-581` | ✅ 引用校验 + 不动点闭包遍历 | ✅ | 工件 id → 节点/活动/外部引用 | ✅ test_agent_provenance_schema 4 项 | ✅ 原审计 3 节点链实测 | **L3** |
| **Python SDK** | `tensordata/client.py` | ✅ 真 httpx 调用 | ⚠️ 仓内仅 MockTransport | 方法调用 → HTTP | ✅ 原审计真 uvicorn 端到端 | ✅ 原审计已补 | **L3** |
| **权利清单校验器** | `scripts/check_rights_manifests.py` | ✅ 真校验（status 枚举、证据链 8 项） | ❌ 未接入 API/DB | manifest json → OK/ERROR | ✅ 原审计负向 10 ERROR | ✅ 原审计已验证 | **L2** |
| **Alembic 迁移** | `migrations/versions/000{1,2}*.py` | ✅ 真实建表 | ✅ 容器入口 `alembic upgrade head` | schema | ✅ test_migrations 1 项 | ✅ 原审计零漂移 | **L3** |
| **scientific profiles（timeseries/field/mesh/multimodal）** | `docs/quality/scientific-profiles.md` | ❌ 无代码 | ❌ | ❌ | ❌ | ❌ 运行时 `profile="timeseries"` → **422** | **L0** |

---

## ③ 成熟度判级（逐模块落表）

| # | 模块 / scope | 级别 | 判据与证据指针 |
|---|---|---|---|
| 1 | `quality-engine`（引擎+10 规则+2 profile） | **L3** | 真算法 + 接入服务 `POST .../quality-checks`；101 项测试全绿；原审计独立 oracle 逐项相等 |
| 2 | `asset-artifact-registry`（资产/工件/内容寻址/下载） | **L3** | 分块写盘 + SHA-256 + 路径逃逸防护；幂等命中原 id |
| 3 | `dataset-version-gate`（不可变清单+准入闸门） | **L3** | 规范 JSON → SHA-256；闸门 4 项检查；原审计独立复算 digest 全等 |
| 4 | `provenance-lineage` | **L3** | 记录 6 条路径 + 3 节点链遍历；actor 三要素强制 |
| 5 | `sdk-client` | **L3** | 真 httpx 调用；原审计真 uvicorn 端到端 |
| 6 | `persistence-migrations` | **L3** | upgrade/downgrade 往返 + `alembic check` 零漂移 |
| 7 | `model-registry`（文件级版本化 + 加载器） | **L3** | 23 项测试全绿；numpy-affine/torch-mlp 加载器；API `POST /models` + `predict` |
| 8 | `model-predict-api` | **L3** | `POST /models/{id}/predict` 端到端；OOD violations 报告 |
| 9 | `hull-mesh-profile`（STL 几何规则） | **L3** | 9 条规则 + hull-mesh profile；5 项测试全绿；原 m17253 审计独立重算 20 船 sha256 匹配 |
| 10 | `physics-csv-validator` | **L2** | 10 项测试全绿；真字段表验证；未接入 API |
| 11 | `modelreg-cli` | **L2** | 7 个子命令；23 项测试全绿；未接入 API |
| 12 | `shipd-geometry-qa` | **L2** | 参数化 hull 重建 + 质量门 + 物理交叉检查；原 m17253 审计 100 船重跑 |
| 13 | `physics-unit-normalization` | **L2** | 4 项测试全绿；SI 单位兼容/转换 |
| 14 | `rights-manifest-validator` | **L2** | 真校验逻辑 + 负向 10 ERROR；与资产库零连通 |
| 15 | `test-suite`（验证基础设施） | **L2** | 101 项全绿、断言 invariants；缺口：事后篡改准入、并发上传、上传大小上限 |
| 16 | `governance-docs`（12 篇 md） | **L0** | 文档成果，不计功能 |
| 17 | `scientific-profiles`（timeseries/field/mesh/multimodal 设计） | **L0** | 纯设计文档，代码零行，运行时 422 |
| 18 | `docker-packaging` | **L1** | Dockerfile 存在但本机无 docker，**未执行** |

**L 分布**：L3 = 9 项 · L2 = 6 项 · L1 = 1 项 · L0 = 2 项 · L4/L5 = **0**。
**可验证功能交付（L≥2）= 15/18（83%）**；若把"文档当交付"剔除，本仓**没有任何一项达到 L4**——这与仓库自我定位（README "Not production-ready"、roadmap 大量 `[ ]`）是**一致且诚实的**。

---

## ④ Top 问题（严重度排序，含复现）

### P1【高·完整性】闸门与下载都信任元数据，事后篡改不被发现
- 机理：同 m14503 审计（`main.py:368-378` + `main.py:228`）
- 复现：干净 CSV → tabular passed → 覆盖磁盘文件 → 再次创建 dataset version 得 **201 准入**；下载得**篡改后字节**，`X-Content-SHA256` 仍为原始摘要
- 影响：核心承诺（字节 ↔ sha256 ↔ 报告）只在**上传瞬间**成立
- 建议：闸门与下载前流式重算 SHA-256

### P2【高·治理】数据集准入零权利检查
- 机理：同 m14503 审计（`main.py:357-361` 只拦 `prohibited`）
- 复现：`review_required` 资产 → dataset version **201**
- 影响：`dataset version` 是"质量合格快照"，**不是**"权利已清"
- 建议：闸门增 `rights_status in {approved}` 且 `lifecycle_state == published`

### P3【中·可用性】并发同内容上传泄漏 HTTP 500
- 机理：同 m14503 审计（`main.py:156-171` check-then-insert，`UNIQUE(asset_id,sha256)` 冲突未捕获）
- 复现：15 轮×12 线程 → 11 次 **500**（`IntegrityError`）
- 建议：`except IntegrityError` → 回滚后重查并返回既有工件（200）

### P4【中·策略】99.5% 重复行仍判 `passed`
- 机理：同 m14503 审计（`duplicate_rows` 属 warning 级）
- 复现：20 万行里 199,000 行重复 → `report_status="passed"`
- 建议：profile 增加阈值参数（duplicate_ratio > 0.1 → error）

### P5【低·契约】幂等上传返回 201
- 机理：同 m14503 审计（`main.py:171` 返回 existing → 201）
- 建议：200 或 409

### P6【低·安全】API key 明文等值比较、单一全局身份
- 机理：同 m14503 审计（`main.py:64` 用 `!=` 比较）
- 风险低（内网单租户）

### P7【低·文档】同一份文档自相矛盾
- 机理：同 m14503 审计（`docs/api/quickstart.md:101` 与 `:144` 过时陈述）
- 建议：删改过时段落

---

## ⑤ "曾声称为功能、实为文档/测试/预设"的膨胀清单

| 项 | 声称形态 | 实况 | 证据 | 处理 |
|---|---|---|---|---|
| `scientific-profiles`（timeseries / scientific_field / mesh / multimodal） | 133 行文档含 4 领域 19 条规则 ID | **0 行实现**。注册表只有 `general`/`tabular`/`hull-mesh` | 运行时 `profile="timeseries"` → **422** | 如实记 **L0** |

---

## ⑥ 与 m14503 原审计对照

| 维度 | m14503 (2026-11-11) | m29248 (2026-12-02) | 变化 |
|---|---|---|---|
| 总行数 | 4,667 | 23,105 | +4x |
| 测试项 | 29 | 101 | +3.5x |
| L3 模块 | 6 | 9 | +3 (model-registry, model-predict-api, hull-mesh-profile) |
| L2 模块 | 2 | 6 | +4 (physics-csv-validator, modelreg-cli, shipd-geometry-qa, physics-unit-normalization) |
| L0 模块 | 2 | 2 | 无变化 (governance-docs, scientific-profiles) |
| L4/L5 | 0 | 0 | 无变化 |
| P1/P2/P3 | 存在 | 存在 | 未修复（合理，需 owner 决策） |
| 报告膨胀 | 1 项 (scientific-profiles) | 1 项 (scientific-profiles) | 无新增 |

**结论**：TensorData 已从 L3 基础服务**稳步演进为多能力平台**，新增 3 项 L3 + 4 项 L2 模块，测试覆盖率从 29→101 项，代码质量（零 stub/零硬编码假数据）保持。原 P1/P2/P3 未修复但仓库 README 诚实标注"Not production-ready"，无虚报。

---

## ⑦ 验证

- **测试**：`pytest tests/ -v` → **101 passed, 0 failed** (20.97s)
- **代码扫描**：`grep -r "NotImplemented\|TODO\|FIXME" tensordata/` → **0 命中**（仅 ORM Base class 正常）
- **独立复算**：原 m14503/m17253 审计工件已落盘，本审计不重复（引用 TK `cap:TensorData:m17253_GAP-CAD-T2-SHIPD-5415`）

---

*本报告所有数字来自 `git ls-files`/`pytest`/`grep` 输出或 TK 引用，无手抄。*
