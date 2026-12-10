## ADDED Requirements

### Requirement: 知识库提醒
`watch` SHALL 在新开仓、加仓和新出现的入场挂单时，用计划预检登记的同一组知识库规则、同一套输入定义求值。方向取持仓方向或挂单方向（`BUY` 为做多、`SELL` 为做空）。入场挂单指该合约没有反向持仓的挂单；平仓方向的挂单（含保护止损单）MUST NOT 触发。命中且禁止该方向的规则 SHALL 发出 `KNOWLEDGE_REMINDER` 提醒，级别 `INFO`，写明规则 ID、规则名、实际输入值和阈值，标明 `UNVALIDATED`、只提醒，详情带 `knowledge_refs`。同一账户、合约、方向、知识库规则在静默窗口内 MUST NOT 重复提醒。watch 启动后第一轮已存在的挂单 MUST NOT 当作新挂单。知识库求值失败或输入不足时 MUST NOT 影响其他规则，只记为无法评估。`knowledge.watch` 为 `false`、或知识库提醒整体关闭时 SHALL 不求值。

#### Scenario: 下跌中挂限价买单
- **WHEN** 没有 QQQ 持仓，新出现一张 QQQ 限价买单，最近 10 根中 8 根收在 EMA20 下方
- **THEN** 发出一条 `KNOWLEDGE_REMINDER`（`R-CTX-014`），级别 `INFO`，写明 8 根和阈值 7

#### Scenario: 挂单成交后不重复
- **WHEN** 上面那张买单 3 分钟后成交，出现 QQQ 多仓
- **THEN** 不再发出 `R-CTX-014` 提醒

#### Scenario: 保护止损单不触发
- **WHEN** 持有 ES 多仓，新挂了一张 ES 卖出止损单
- **THEN** 不做知识库求值

#### Scenario: 命中但方向无关
- **WHEN** 新开 ES 空仓，`R-CTX-014`（禁止做多）命中
- **THEN** 不发出提醒

#### Scenario: 隔夜挂单
- **WHEN** watch 09:25 启动时已有一张前一天留下的买单
- **THEN** 不对它提醒

#### Scenario: 知识库不可用
- **WHEN** 知识库文件损坏，同一轮出现裸仓
- **THEN** 仍发出 `NAKED_POSITION`，知识库提醒记为无法评估
