## MODIFIED Requirements

### Requirement: 只用于人工轨提醒
这些输入 SHALL 只在人工轨使用：计划预检，以及 `watch` 的知识库提醒。它们不进入策略、引擎、研究切分、基线、聚合或评测。`watch` 求值时的决策时点是本轮快照的取数时刻。

#### Scenario: 研究运行
- **WHEN** 运行一次历史回放或基线
- **THEN** 不计算、不读取这些输入

#### Scenario: watch 求值的时点
- **WHEN** watch 在 10:31:20 取到的快照里出现新开仓
- **THEN** 输入只用 10:31:20 已收线、已可见的 K 线
