## ADDED Requirements

### Requirement: 股票类品种的 K 线
股票类品种 SHALL 可以有 5 分钟线进运行库，前提是该品种在实时放行窗口内登记。这些 K 线只有 RTH 时段，合约标识是代码本身。它们 SHALL 有自己的交易日状态（来源、应有根数、实有根数、缺口、是否完整），但 MUST NOT 生成 1 小时派生线和参考价位。期货品种的派生线、交易日状态和换月 MUST 不受影响。

#### Scenario: 导入 QQQ 的一天
- **WHEN** 导入 QQQ 某交易日完整的 78 根 RTH 5 分钟线
- **THEN** 该日交易日状态为完整、来源 `alpaca_iex`、合约 `QQQ`，没有生成 1 小时线

#### Scenario: 期货不变
- **WHEN** 同一次导入里同时有 ES 的 K 线
- **THEN** ES 的派生线和交易日状态与只导入 ES 时完全相同
