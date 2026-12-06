# Brooks 价格行为知识库

把 Al Brooks《Trading Price Action》三部曲（Trends／Trading Ranges／Reversals）蒸馏成带出处、带验证状态、可机器校验的结构化知识库。规格见 `openspec/specs/trading-knowledge-base/`。

## 用途与边界

- 只给人工轨的解释和纪律提醒当依据：`PretradeCheck`、`ScanExplanation`、`SessionReview` 可以用 `knowledge_refs` 引用这里的 ID。
- **不出交易信号。** 信号、风控、手数和盈亏由 Python 决定；知识库不接 `on_bar`，不改 `pa_brooks`。
- **实际有效性一律 `UNVALIDATED`，回测结果一律 `NOT_RUN`。** 想回测某个 Setup，另开 change，走"人工代码分支、逐 bar 向量验收、独立基线建档"。
- 原书文件不进仓库，放在 `config/paths.yaml` 的 `books_root`（默认 `~/trading-agent-data/books`），这里只登记摘要。原文引用每处不超过 300 个字符。
- 原书没登记之前，不写任何 `origin: BOOK` 的条目，也不凭记忆补写。

## 文件

| 文件 | 内容 |
| --- | --- |
| `kb.yaml` | 名称和语义版本 |
| `SOURCES.yaml` / `SOURCE_INDEX.md` | 原书登记（机器可读／人读） |
| `PROGRESS.yaml` | 逐章阅读进度 |
| `KNOWLEDGE_BASE.jsonl` | 知识单元，一行一条 |
| `DECISION_RULES.yaml` | 决策规则 |
| `SETUPS.yaml` | 交易 Setup |
| `TEST_CASES.jsonl` | 规则和 Setup 的测试用例（只用合成输入） |
| `ARCHIVE.jsonl` | 被新版本取代的旧条目，只追加 |
| `CHANGELOG.md` | 变更记录，每条带一个 yaml 块 |
| `MASTER_SYSTEM_PROMPT.md` / `EXECUTION_WORKFLOW.md` | Agent 提示词与执行流程 |
| `SKILLS/<name>/` | `SKILL.md` + `output.schema.json` |
| `KNOWLEDGE_MAP.md`、`MENTAL_MODELS.md`、`CONFLICT_MATRIX.md`、`VALIDATION_REPORT.md` | 三本书处理完之后写 |

## ID

| 前缀 | 例 | 说明 |
| --- | --- | --- |
| 知识单元 | `KU-<分类>-<书>-<序号>` | 分类码见下；书码 `TR`、`RG`、`RV`，AI 推导的用 `AI` |
| 规则 | `R-<层级>-<序号>` | 层级 `RISK`、`CTX`、`SET`、`TRG`、`EXE` |
| Setup | `S-<序号>` | 三位 |
| 测试 | `T-<目标>-<类别>-<序号>` | 类别 `NORMAL`、`BOUNDARY`、`COUNTER`、`CONFLICT`、`MISSING`、`EXTREME`、`UNSEEN` |
| 思维模型／冲突 | `MM-<序号>`／`C-<序号>` | |

分类码：`REG` 市场环境、`STR` 市场结构、`AID` 主导方向、`TRC` 趋势延续、`REV` 反转、`RNG` 区间、`BRK` 突破、`FBO` 假突破、`LIQ` 流动性、`ENT` 入场触发、`POS` 持仓管理、`EXT` 离场、`RSK` 风险管理、`PSY` 交易心理、`NTC` 禁止交易。

ID 一经发布不复用。修改条目时 `version` 加一，旧版本原样追加进 `ARCHIVE.jsonl`。

## 阈值和条件

- 规则和 Setup 里的数值一律写成阈值对象 `{value, unit, basis, source?}`。`basis` 是 `AUTHOR_STATED`（原书明确给出，必须带出处）或 `PARAMETER_TO_TEST`（待回测参数）。
- 规则条件是一个受限表达式：特征名、`thr.<阈值名>`、字符串和布尔常量、比较、`and`／`or`／`not`、`in`、加减乘除。除 `0` 以外不许写数字字面量，用到的特征必须列在 `required_inputs` 里。

## 校验

```
uv run python -m trading_agent knowledge validate            # 只查仓库内文件
uv run python -m trading_agent knowledge validate --check-sources   # 另核对 books_root 下原书的 sha256
```
