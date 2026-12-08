## ADDED Requirements

### Requirement: 知识库提醒
对有 5 分钟行情的期货品种，预检 SHALL 用登记的知识库规则（首版 `R-RISK-005`、`R-RISK-006`、`R-CTX-014`、`R-CTX-015`、`R-CTX-016`、`R-CTX-017`）对计划求值，并逐条给出 `FIRED`、`NOT_FIRED` 或 `INSUFFICIENT_INPUT`（附缺失的输入名）。命中且禁止计划方向的规则（`FORBID_ALL`，或与计划同向的 `FORBID_LONG`／`FORBID_SHORT`）SHALL 生成一条提醒，写明规则 ID、规则名、实际输入值和阈值，并标明 `UNVALIDATED`。股票类品种的知识库部分 SHALL 全部为 `INSUFFICIENT_INPUT`。

#### Scenario: 均线下方想做多
- **WHEN** ES 计划做多，最近 10 根中 8 根收在 EMA20 下方
- **THEN** 知识库部分 `R-CTX-014` 为 `FIRED`，并生成一条提醒，写明 8 根和阈值 7

#### Scenario: 命中但方向无关
- **WHEN** ES 计划做空，`R-CTX-014`（禁止做多）命中
- **THEN** `R-CTX-014` 记为 `FIRED`，但不生成提醒

#### Scenario: 股票类品种
- **WHEN** 计划品种是 QQQ
- **THEN** 登记的规则全部为 `INSUFFICIENT_INPUT`，不生成提醒

### Requirement: 知识库提醒不改变预检结论
知识库部分 SHALL NOT 改变预检结论、策略一致性、账户风险状态、`discipline_flags` 和风险预留；它只增加提醒和引用。

#### Scenario: 一致但有提醒
- **WHEN** 策略一致性为 `ALIGNED`、账户风险通过，而 `R-CTX-016` 命中
- **THEN** 结论仍为 `ALIGNED`，另有一条紧凑区间的提醒

### Requirement: 知识库引用
有提醒时，预检的 `PretradeCheck` SHALL 带 `knowledge_refs`：本次加载的 `kb_version`，以及生成提醒的规则 ID 和它们引用的知识单元 ID（最多 20 个）。没有提醒时不带该字段。

#### Scenario: 引用随提醒给出
- **WHEN** 一份计划命中 `R-CTX-016`
- **THEN** `knowledge_refs.ids` 含 `R-CTX-016` 和它的知识单元，`kb_version` 等于本次加载的版本

### Requirement: 知识库不可用时预检照常
知识库加载或求值失败时，预检 SHALL 照常给出结论和风险部分，知识库部分记为不可用并写明原因，不带 `knowledge_refs`。

#### Scenario: 知识库文件损坏
- **WHEN** 知识库加载失败
- **THEN** 计划照常登记，知识库部分状态为 `UNAVAILABLE`
