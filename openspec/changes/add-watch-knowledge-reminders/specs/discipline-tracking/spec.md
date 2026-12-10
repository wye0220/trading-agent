## MODIFIED Requirements

### Requirement: 提醒与纪律的每日指标
每日指标 SHALL 包含每类提醒的次数、从触发到解除的时长、到当日结束仍未解除的比例，以及每类纪律事件的次数。可判定与未知的数量 MUST 分开列出。知识库提醒（`KNOWLEDGE_REMINDER`）MUST NOT 计入这些指标，也 MUST NOT 让没有成交的交易日变成有活动。

#### Scenario: 分列未知
- **WHEN** 当日 5 笔已平仓交易中 2 笔因缺少订单事件无法判定
- **THEN** 指标中可判定数为 3，未知数为 2

#### Scenario: 知识库提醒不计入
- **WHEN** 当日有 1 条 `NAKED_POSITION` 和 3 条 `KNOWLEDGE_REMINDER`
- **THEN** 提醒指标只有 `NAKED_POSITION` 一类，计 1 次
