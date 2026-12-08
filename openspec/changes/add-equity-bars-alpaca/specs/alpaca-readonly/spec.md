## MODIFIED Requirements

### Requirement: 只读
Alpaca 适配器 SHALL 只读取持仓、挂单、订单记录、成交，以及登记的股票类品种的 5 分钟线。网络访问 MUST 只发 GET 请求，只连两个读取主机：模拟盘账户地址和行情数据地址（`data.alpaca.markets`）。代码中 MUST NOT 出现下单、改单、撤单或平仓的调用，测试须断言这一点。人工轨模块本身不含网络代码。

#### Scenario: 源码检查
- **WHEN** 检查适配器的源码
- **THEN** 只有一处网络请求，方法为 GET，主机只能是模拟盘地址或行情数据地址，端点都是读取类

#### Scenario: 不在白名单的主机
- **WHEN** 有代码试图通过这处网络请求访问其他主机
- **THEN** 请求在发出之前被拒绝
