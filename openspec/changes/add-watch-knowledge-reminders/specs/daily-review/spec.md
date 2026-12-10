## MODIFIED Requirements

### Requirement: 人工轨
指定账户时，复盘 SHALL 先报 `plan_coverage`，再分别评价计划执行和策略一致性，列出纪律事件，并逐条回顾当日的 `watch` 提醒（触发原因、处理时长、提醒后是否再犯）。证据不足的标 `UNKNOWN`，纪律比例的分母只含可判定的动作，未知数量单列。`plan_coverage` 低于阈值时纪律结论 MUST 标注样本不足。当日的知识库提醒（`KNOWLEDGE_REMINDER`）SHALL 单列一节（时刻、品种、方向、触发方式、规则 ID 和输入值），MUST NOT 按纪律提醒回顾，也 MUST NOT 生成未解除或重复提醒的观察。

#### Scenario: 覆盖率不足
- **WHEN** 当日 4 次开仓里只有 1 次有事前计划
- **THEN** 复盘先报 `plan_coverage` 为 25%，并标注样本不足

#### Scenario: 没有人工成交
- **WHEN** 该账户当日没有成交
- **THEN** 人工轨写明没有成交，`plan_coverage` 为空

#### Scenario: 知识库提醒单列
- **WHEN** 当日有 2 条 `KNOWLEDGE_REMINDER`，都没有解除时刻
- **THEN** 复盘的知识库提醒一节列出这 2 条，观察里没有因它们产生的 `WATCH_ALERT_UNRESOLVED`
