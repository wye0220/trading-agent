## MODIFIED Requirements

### Requirement: 知识库提醒
对计划品种，预检 SHALL 用登记的知识库规则（首版 `R-RISK-005`、`R-RISK-006`、`R-CTX-014`、`R-CTX-015`、`R-CTX-016`、`R-CTX-017`）对计划求值，并逐条给出 `FIRED`、`NOT_FIRED` 或 `INSUFFICIENT_INPUT`（附缺失的输入名）。命中且禁止计划方向的规则（`FORBID_ALL`，或与计划同向的 `FORBID_LONG`／`FORBID_SHORT`）SHALL 生成一条提醒，写明规则 ID、规则名、实际输入值和阈值，并标明 `UNVALIDATED`。股票类品种按输入实际是否可得求值：有 K 线时 K 线类规则照常求值，需要策略状态的输入仍为缺失。

#### Scenario: 均线下方想做多
- **WHEN** ES 计划做多，最近 10 根中 8 根收在 EMA20 下方
- **THEN** 知识库部分 `R-CTX-014` 为 `FIRED`，并生成一条提醒，写明 8 根和阈值 7

#### Scenario: 命中但方向无关
- **WHEN** ES 计划做空，`R-CTX-014`（禁止做多）命中
- **THEN** `R-CTX-014` 记为 `FIRED`，但不生成提醒

#### Scenario: QQQ 下跌中想做多
- **WHEN** QQQ 计划做多，运行库里有 QQQ 的 K 线，最近 10 根中 8 根收在 EMA20 下方
- **THEN** `R-CTX-014` 为 `FIRED` 并生成提醒；`R-RISK-005` 为 `INSUFFICIENT_INPUT`（缺 `new_second_entry_setup`）

#### Scenario: 股票类品种
- **WHEN** 计划品种是 SPY 或 QQQ，运行库里没有它的 K 线
- **THEN** 登记的规则全部为 `INSUFFICIENT_INPUT`，不生成提醒
