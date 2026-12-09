# knowledge-rule-inputs Specification

## Purpose

由 Python 从决策时点已可见的 5 分钟线和人工成交账本计算知识库规则需要的输入，使知识库规则能在人工轨里求值；每个输入有固定定义，算不出时明确为缺失，不猜测。

## Requirements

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

### Requirement: 行情过期时输入缺失
最新一根可见 5 分钟线的收线时刻早于 `t` 超过登记的最大陈旧根数时，所有基于 K 线的输入 SHALL 为缺失。

#### Scenario: 行情中断
- **WHEN** 最近一根可见 K 线是 40 分钟前收线，最大陈旧根数为 3
- **THEN** `bars_below_ema_last10`、`bars_above_ema_last10`、`in_tight_trading_range`、`position_in_day_range` 都为缺失

### Requirement: 均线一侧的根数
`bars_below_ema_last10` SHALL 为最近 10 根已收线 5 分钟线中收盘价严格低于该根 EMA20 的根数；`bars_above_ema_last10` 为严格高于的根数；等于 EMA20 的不计入任何一侧。EMA20 按项目统一定义在同一实际合约的可见 K 线上计算。可用的 K 线不足以得到最近 10 根的 EMA20 时，两者均为缺失。

#### Scenario: 七根在下方
- **WHEN** 最近 10 根中 7 根收盘低于各自的 EMA20，2 根高于，1 根等于
- **THEN** `bars_below_ema_last10` 为 7，`bars_above_ema_last10` 为 2

#### Scenario: 均线未就绪
- **WHEN** 合约只有 15 根可见 K 线
- **THEN** 两个输入都为缺失

### Requirement: 当日区间位置与时刻
`time_et_minutes` SHALL 为 `t` 在 America/New_York 的分钟数（0–1439）。`position_in_day_range` SHALL 为（最新收盘 − 当日 RTH 已出现的最低价）÷（当日 RTH 已出现的最高价 − 最低价），取值 0–1；当日还没有已收线的 RTH K 线，或最高价等于最低价时为缺失。

#### Scenario: 盘前
- **WHEN** 预检在美东 09:00 进行
- **THEN** `time_et_minutes` 为 540，`position_in_day_range` 为缺失

#### Scenario: 区间中部
- **WHEN** RTH 至今最高 5010、最低 5000，最新收盘 5005
- **THEN** `position_in_day_range` 为 0.5

### Requirement: 紧凑交易区间
`in_tight_trading_range` SHALL 在最近 N 根已收线 RTH 5 分钟线的总高度（最高价 − 最低价）不大于 k × ADR10 时为真，否则为假。N 和 k 在配置里登记，并标明来源：k 引用原书的“约日均区间的 1/4–1/5”，N 为 `PARAMETER_TO_TEST`。ADR10 不可用或当日已收线的 RTH K 线少于 N 根时为缺失。

#### Scenario: 窄幅横盘
- **WHEN** N 为 10、k 为 0.25、ADR10 为 60 点，最近 10 根 RTH K 线总高度 12 点
- **THEN** `in_tight_trading_range` 为真

#### Scenario: 开盘不久
- **WHEN** 当日只有 6 根已收线的 RTH K 线，N 为 10
- **THEN** `in_tight_trading_range` 为缺失

### Requirement: 同向止损次数与新的二次入场
`stops_same_direction_today` SHALL 为同一账户、同一交易日、同一品种根、与计划同方向的仓位在 `t` 之前以止损出场的平仓笔数（未隔离）。`new_second_entry_setup` SHALL 在策略状态可用且当前有一个与计划同方向、仍在有效期内、标签为 H2 或 L2 的信号时为真；策略状态可用但没有这样的信号时为假；策略状态不可用或品种没有正式策略时为缺失。

#### Scenario: 止损一次后没有新形态
- **WHEN** 当日同品种多单止损过一次，策略状态可用，当前没有做多的 H2 信号
- **THEN** `stops_same_direction_today` 为 1，`new_second_entry_setup` 为假

#### Scenario: 股票类品种
- **WHEN** 计划品种是 QQQ
- **THEN** `new_second_entry_setup` 为缺失

### Requirement: 本次不计算的输入
需要上月净 R 的 `prev_month_net_r`，以及本次没有定义的其他规则输入，SHALL 始终为缺失，不得用替代量（如美元盈亏）代替。

#### Scenario: 上月净 R
- **WHEN** 账户上月有已实现美元盈亏，但成交没有关联计划
- **THEN** `prev_month_net_r` 为缺失

### Requirement: 只用于人工轨提醒
这些输入 SHALL 只在人工轨的计划预检里使用，不进入策略、引擎、研究切分、基线、聚合或评测。

#### Scenario: 研究运行
- **WHEN** 运行一次历史回放或基线
- **THEN** 不计算、不读取这些输入

### Requirement: 股票类品种的 K 线类输入
股票类品种 SHALL 与期货一样计算 `bars_below_ema_last10`、`bars_above_ema_last10`、`position_in_day_range`、`in_tight_trading_range`，定义相同；运行库里没有它的 K 线或行情过期时为缺失。`new_second_entry_setup` 对股票类品种仍 SHALL 为缺失（没有正式策略）。

#### Scenario: QQQ 盘中有 K 线
- **WHEN** QQQ 当日已有 20 根 RTH K 线，最近一根刚收线，前 10 个交易日有完整数据
- **THEN** 四个 K 线类输入都有值，`new_second_entry_setup` 为缺失

#### Scenario: QQQ 盘前
- **WHEN** 美东 09:00 预检 QQQ（只有前一交易日 RTH 的 K 线）
- **THEN** K 线类输入因行情过期全部缺失
