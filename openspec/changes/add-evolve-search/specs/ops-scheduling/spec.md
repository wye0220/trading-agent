# Spec Delta

## ADDED Requirements

### Requirement: 夜间搜索
`ops --evolve-search` SHALL 对登记的每个 scope 运行一次候选搜索，并记录心跳。交易日的禁跑时段内 MUST NOT 开始新的回放。有新候选时 SHALL 记 INFO 告警；搜索失败时 SHALL 记 WARN，且不影响盘中节拍、盘后流水和周度聚合。定时任务 MUST 由用户授权后安装。

#### Scenario: 处于禁跑时段
- **WHEN** 在交易日 10:00 ET 启动
- **THEN** 不调用模型也不回放，状态 `BLACKOUT`

#### Scenario: 搜索进入禁跑时段
- **WHEN** 一次回放结束时已到交易日 09:00 ET
- **THEN** 保存结果后停止，停止原因 `BLACKOUT`

#### Scenario: 搜索失败
- **WHEN** 模型不可用
- **THEN** 记一条 WARN，当晚其他任务照常运行
