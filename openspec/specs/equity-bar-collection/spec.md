# equity-bar-collection Specification

## Purpose

只读地采集股票类品种（SPY、QQQ）的 5 分钟线进运行库，供人工轨的知识库提醒等使用。来源是 Alpaca 行情接口的 IEX 实时数据，只取 RTH，不进研究、基线、聚合和评测。

## Requirements

### Requirement: 来源与品种
系统 SHALL 从 Alpaca 行情接口取已登记、在实时放行窗口内的股票类品种的 5 分钟线，数据源为 IEX，来源名记为 `alpaca_iex`。合约标识 SHALL 是代码本身。没有登记或不在放行窗口内的品种 MUST NOT 被请求或写入。

#### Scenario: 登记的两只
- **WHEN** 放行窗口登记了 SPY 和 QQQ
- **THEN** 一次采集取这两只的 5 分钟线，写入的行来源为 `alpaca_iex`，合约标识分别为 `SPY`、`QQQ`

#### Scenario: 未放行的代码
- **WHEN** 放行窗口没有登记 IWM
- **THEN** 不请求 IWM，也不写它的 K 线

### Requirement: 只取 RTH 的已收线 K 线
采集 SHALL 只保留起始时刻落在当日 RTH（按交易日历，含提前收盘）内、且收线时刻不晚于取数时刻的 K 线。盘前、盘后、未走完的 K 线 MUST 被丢弃并计数。

#### Scenario: 盘中取数
- **WHEN** 10:32 ET 取数，返回里有 10:25 和 10:30 两根
- **THEN** 只写入 10:25 那根，10:30 记为未收线

#### Scenario: 盘前线
- **WHEN** 返回里有 08:00 ET 的 K 线
- **THEN** 它被丢弃，计入时段外

### Requirement: 真实的可用时点
每根写入的 K 线 SHALL 以取数时刻作为可用时点（`available_at_estimated` 为假）。同一根 K 线内容变化时 SHALL 作为新的 revision 写入，内容不变时不重复写。

#### Scenario: 重复采集
- **WHEN** 同一根 K 线在两轮采集中内容相同
- **THEN** 第二轮不产生新行

#### Scenario: 内容修订
- **WHEN** 第二轮返回的同一根 K 线成交量变了
- **THEN** 写入 revision 2，可用时点为第二轮的取数时刻

### Requirement: 价格取整
价格不是 0.01 美元整数倍的 K 线（如中间价成交）SHALL 按最近的 0.01 取整（四舍五入，0.005 进位）后写入，并在采集结果里报告取整的价格个数。

#### Scenario: 半分价
- **WHEN** 某根 K 线的最高价是 600.125
- **THEN** 写入 600.13，采集结果的取整计数加 1

### Requirement: 回补
采集 SHALL 从该品种已有的最后一个交易日（没有时从放行首日）起取到当前时刻，以补上缺失的日子；首次运行即回补到放行首日。

#### Scenario: 首次运行
- **WHEN** 放行首日是 2026-11-24，库里还没有 QQQ 的 K 线
- **THEN** 采集写入 2026-11-24 起每个交易日的 RTH K 线

### Requirement: 失败时不产生数据
凭证缺失、网络或鉴权失败、返回无法解析时，采集 SHALL 不写任何 K 线，返回失败状态和原因（不含凭证），并记一条去重的告警。

#### Scenario: 没有凭证
- **WHEN** 没有 Alpaca 凭证
- **THEN** 结果为 `CREDENTIALS_MISSING`，没有新行

### Requirement: 盘中调度
盘中定时任务 SHALL 在每轮节拍之前采集一次股票类品种的 K 线。采集失败 MUST NOT 阻止期货的采集和节拍。

#### Scenario: Alpaca 不可用
- **WHEN** 这一轮 Alpaca 请求超时
- **THEN** 期货的本地线采集和节拍照常运行，日志记下失败

### Requirement: 只供人工轨
股票类品种的 K 线 SHALL 只供人工轨使用（计划预检、watch、复盘），MUST NOT 进入策略、引擎扫描、研究切分、基线、聚合或评测。

#### Scenario: 节拍扫描
- **WHEN** 节拍扫描各 scope
- **THEN** 不为 SPY、QQQ 运行策略
