## MODIFIED Requirements

### Requirement: 只用决策时点可见的数据
知识库规则输入 SHALL 只用决策时点 `t` 已收线且已可见（`bar_end_utc <= t`、`available_at_utc <= t`，取当时可见的最高 revision）的 K 线，以及 `t` 之前已入库、未隔离的人工成交。K 线 SHALL 取当日实际合约、当日所用的同一来源：期货按现行换月规则确定实际合约，股票类品种的合约就是代码本身。

#### Scenario: 未收线的 K 线不参与
- **WHEN** 预检时刻落在一根 5 分钟线的中途
- **THEN** 这根 K 线不参与任何输入的计算

#### Scenario: 晚到的修订
- **WHEN** 某根 K 线在 `t` 之后才出现 revision 2
- **THEN** 计算使用 revision 1

#### Scenario: 股票的合约
- **WHEN** 计划品种是 QQQ
- **THEN** 取合约标识为 `QQQ` 的 K 线

## ADDED Requirements

### Requirement: 股票类品种的 K 线类输入
股票类品种 SHALL 与期货一样计算 `bars_below_ema_last10`、`bars_above_ema_last10`、`position_in_day_range`、`in_tight_trading_range`，定义相同；运行库里没有它的 K 线或行情过期时为缺失。`new_second_entry_setup` 对股票类品种仍 SHALL 为缺失（没有正式策略）。

#### Scenario: QQQ 盘中有 K 线
- **WHEN** QQQ 当日已有 20 根 RTH K 线，最近一根刚收线，前 10 个交易日有完整数据
- **THEN** 四个 K 线类输入都有值，`new_second_entry_setup` 为缺失

#### Scenario: QQQ 盘前
- **WHEN** 美东 09:00 预检 QQQ（只有前一交易日 RTH 的 K 线）
- **THEN** K 线类输入因行情过期全部缺失
