# Proposal：Al Brooks 三部曲知识库（人工轨解释与纪律用）

## Why

`pa_brooks` v1.0 只实现了 Spike 回调的 H／L 计数，`docs/strategy-spec.md` 第四节的十三条量化草案（楔形、MTR、失败突破等）没有可追溯的原书出处，也没人确认。人工轨的预检、watch 和复盘解释目前只能引用策略状态，没法引用"书上怎么说、在什么条件下成立"。我反复抄底、过早卖出和拖延止损，这些纪律问题书里有大量论述，但项目里没有结构化、能引用、能校验的版本。

把 Brooks 的 *Trading Price Action* 三部曲（Trends／Trading Ranges／Reversals）蒸馏成带出处、带验证状态的结构化知识库，给人工轨的解释和纪律提醒当依据；同时把它和策略草案对上号，供以后的人工代码分支挑规则用。

## What Changes

- 新增知识库目录 `docs/knowledge/brooks/`，产物按用户列的清单：`KNOWLEDGE_MAP.md`、`KNOWLEDGE_BASE.jsonl`、`MENTAL_MODELS.md`、`DECISION_RULES.yaml`、`SETUPS.yaml`、`CONFLICT_MATRIX.md`、`EXECUTION_WORKFLOW.md`、`SKILLS/`、`TEST_CASES.jsonl`、`VALIDATION_REPORT.md`、`SOURCE_INDEX.md`、`CHANGELOG.md`、`MASTER_SYSTEM_PROMPT.md`，另加一个阅读进度台账 `PROGRESS.yaml`。
- 新增 JSON Schema（`schemas/knowledge/`），覆盖知识单元、决策规则、Setup、测试用例和来源登记。
- 新增确定性校验命令 `uv run python -m trading_agent knowledge validate`：查 schema、ID 唯一、交叉引用、每条都有出处、阈值都有来源标记、验证状态不越级、引用原文不超长。
- 原书文件不进仓库：放在数据根目录 `books/` 下，只在 `SOURCE_INDEX.md` 登记 sha256、版本和页码体系。
- 人工轨 LLM 输出（`PretradeCheck`、`ScanExplanation`、`SessionReview`）增加可选字段 `knowledge_refs`。引用的 ID 必须存在于当时加载的知识库版本，否则整条输出按现有规则丢弃。
- 逐章蒸馏按批次进行，前提是原书文件已登记。原文没到之前，框架、schema、校验和空进度台账可以先交付。
- **不做**：不改 `pa_brooks` 策略代码和配置，不实现新 StrategyProvider，不跑回测，不出任何绩效数字。所有规则和 Setup 的验证状态最高只到 `LOGIC_CHECKED`，实际有效性一律 `UNVALIDATED`。

## Capabilities

### New Capabilities

- `trading-knowledge-base`：蒸馏知识库的结构、出处、验证状态、版本和校验规则；以及从知识库生成的 Agent 提示词与 Skills 的约束。

### Modified Capabilities

- `llm-context-contract`：人工轨三类输出可带 `knowledge_refs`，引用必须指向已加载的知识库版本；上下文可带裁剪后的规则摘要，受原有 token 预算约束。

## Impact

- 新增：`docs/knowledge/brooks/**`、`schemas/knowledge/*.schema.json`、`src/trading_agent/knowledge/`（加载与校验）、`cli.py` 新子命令、`tests/test_knowledge.py`。
- 修改：`schemas/PretradeCheck.schema.json`、`ScanExplanation.schema.json`、`SessionReview.schema.json`（加可选字段，旧输出仍然合法）；`engine/llm.py` 的输出校验加引用检查；`config/paths.yaml` 登记 `books_root`。
- 不涉及 FROZEN_CONTRACT：不改 SQLite 表、状态枚举和引擎接口。
- 依赖：沿用已有的 `jsonschema`、`pyyaml`，不加新依赖。
- 外部输入：三部曲的电子版由用户提供。没有原文时只能交付框架，不得凭记忆补写知识单元。
