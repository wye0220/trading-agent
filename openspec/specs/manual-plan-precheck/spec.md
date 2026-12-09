# manual-plan-precheck Specification

## Purpose

让交易员在下单之前登记计划并得到一份预检：计划是否符合当前策略、有哪些纪律问题、账户风险是否允许。预检只给结论，不替交易员下单。

## Requirements

### Requirement: 登记计划
`plan` SHALL 接受账户、策略家族、实际合约、方向、入场、止损、目标、手数、理由和失效时间，生成唯一的 `plan_id`，记录提交时刻和预检时的版本。新计划的状态为 `DRAFT`。

#### Scenario: 登记
- **WHEN** 提交一份字段齐全的计划
- **THEN** 返回 `plan_id`，计划状态为 `DRAFT`，没有预留任何预算

### Requirement: 一行快捷语法
`plan` SHALL 接受"根代码 方向 入场 止损 目标 手数 理由"的一行写法，把根代码解析为当日实际合约并在输出中回显。账户和失效时间取配置的默认值。

#### Scenario: 正确解析
- **WHEN** 输入 `plan ES L 5000 4995 5010 1 PA Spike H1`
- **THEN** 计划为做多、入场 5000、止损 4995、目标 5010、1 手，理由为"PA Spike H1"，输出回显解析出的实际合约

#### Scenario: 字段缺失
- **WHEN** 输入 `plan ES L 5000`
- **THEN** 命令拒绝并指出缺少哪些字段，不生成计划

#### Scenario: 价格不在最小变动价位上
- **WHEN** 入场价写成 5000.10
- **THEN** 命令拒绝并说明原因

### Requirement: 预检的三部分
预检 SHALL 分别给出策略一致性（`ALIGNED`、`DEVIATES` 或 `UNKNOWN`）、账户风险状态及原因、纪律标记，并合成一个结论：风险不通过为 `BLOCKED_BY_RISK`；否则一致性为 `ALIGNED` 时为 `ALIGNED`；其余为 `DEVIATES`。

#### Scenario: 逆势
- **WHEN** 当前处于熊 Spike，计划做多，账户风险允许
- **THEN** 结论为 `DEVIATES`，纪律标记含 `COUNTERTREND_BEFORE_CONFIRMATION`

#### Scenario: 风险不允许
- **WHEN** 账户限额没有批准
- **THEN** 结论为 `BLOCKED_BY_RISK`，原因为 `BUDGET_NOT_APPROVED`

#### Scenario: 没有策略状态
- **WHEN** 该 scope 没有可用的策略状态，账户风险允许
- **THEN** `strategy_alignment` 为 `UNKNOWN`，结论为 `DEVIATES`

#### Scenario: 没有止损
- **WHEN** 计划没有填写止损
- **THEN** 纪律标记含 `NO_STOP`

### Requirement: 无新形态的重试
账户当日最近一次已完结交易是止损出场，而新计划与它同合约同方向且没有对应一个新的 setup 时，预检 SHALL 标记 `RETRY_WITHOUT_NEW_SETUP`。

#### Scenario: 止损后原样再来
- **WHEN** 多单刚止损，又提交一份同合约的做多计划，当前没有新的有效信号
- **THEN** 纪律标记含 `RETRY_WITHOUT_NEW_SETUP`

### Requirement: 激活才预留预算
计划 SHALL 只有在被显式激活时才预留风险预算。激活 MUST 重新预检，风险不通过时计划保持 `DRAFT`。

#### Scenario: 激活成功
- **WHEN** 激活一份风险允许的计划
- **THEN** 计划转为 `ACTIVE`，账户的已预留风险增加

#### Scenario: 激活被拦截
- **WHEN** 激活一份会使当日风险超限的计划
- **THEN** 计划保持 `DRAFT`，账户的已预留风险不变

### Requirement: 过期与取消释放预留
到失效时间仍未成交的计划 SHALL 转为 `EXPIRED`。取消的计划转为 `CANCELLED`。两者 MUST 释放已预留的风险。

#### Scenario: 过期
- **WHEN** 一份 `ACTIVE` 计划过了失效时间仍未成交
- **THEN** 它转为 `EXPIRED`，预留被释放

### Requirement: 状态变化留审计
计划的每次状态变化 SHALL 追加一条审计记录，含前后状态和时刻。更新 MUST 带版本校验。

#### Scenario: 审计轨迹
- **WHEN** 一份计划经历登记、激活、取消
- **THEN** 审计记录依次有这三次变化

### Requirement: 预检不下单
预检与激活 MUST NOT 向任何券商提交、修改或撤销订单。

#### Scenario: 静态检查
- **WHEN** 运行测试套件
- **THEN** 有测试断言人工轨的代码不含下单、改单、撤单的调用

### Requirement: 股票类品种的计划
`plan` SHALL 接受股票类品种。每股计划风险 = 止损距离 + 滑点预算（加该账户的费用），数量为股数，受该账户的单笔预算、日损上限和最大数量约束。预检的策略一致性为 `UNKNOWN`，摘要 MUST 写明该品种没有正式策略、不评价策略一致性。

#### Scenario: 风险在预算内
- **WHEN** 登记 `SPY L 700.50 699.00 705 100`，账户单笔预算 250 美元、滑点预算 2 tick、零佣金
- **THEN** 每股计划风险为 1.52 美元，账户风险通过

#### Scenario: 超过预算
- **WHEN** 同样的计划数量为 200 股
- **THEN** 结论为 `BLOCKED_BY_RISK`，并给出预算允许的最大股数

### Requirement: 知识库提醒
对计划品种，预检 SHALL 用登记的知识库规则（首版 `R-RISK-005`、`R-RISK-006`、`R-CTX-014`、`R-CTX-015`、`R-CTX-016`、`R-CTX-017`）对计划求值，并逐条给出 `FIRED`、`NOT_FIRED` 或 `INSUFFICIENT_INPUT`（附缺失的输入名）。命中且禁止计划方向的规则（`FORBID_ALL`，或与计划同向的 `FORBID_LONG`／`FORBID_SHORT`）SHALL 生成一条提醒，写明规则 ID、规则名、实际输入值和阈值，并标明 `UNVALIDATED`。股票类品种按输入实际是否可得求值：有 K 线时 K 线类规则照常求值，需要策略状态的输入仍为缺失。

#### Scenario: 均线下方想做多
- **WHEN** ES 计划做多，最近 10 根中 8 根收在 EMA20 下方
- **THEN** 知识库部分 `R-CTX-014` 为 `FIRED`，并生成一条提醒，写明 8 根和阈值 7

#### Scenario: 命中但方向无关
- **WHEN** ES 计划做空，`R-CTX-014`（禁止做多）命中
- **THEN** `R-CTX-014` 记为 `FIRED`，但不生成提醒

#### Scenario: QQQ 下跌中想做多
- **WHEN** QQQ 计划做多，运行库里有 QQQ 的 K 线，最近 10 根中 8 根收在 EMA20 下方
- **THEN** `R-CTX-014` 为 `FIRED` 并生成提醒；`R-RISK-005` 为 `INSUFFICIENT_INPUT`（缺 `new_second_entry_setup`）

#### Scenario: 股票类品种
- **WHEN** 计划品种是 SPY 或 QQQ，运行库里没有它的 K 线
- **THEN** 登记的规则全部为 `INSUFFICIENT_INPUT`，不生成提醒

### Requirement: 知识库提醒不改变预检结论
知识库部分 SHALL NOT 改变预检结论、策略一致性、账户风险状态、`discipline_flags` 和风险预留；它只增加提醒和引用。

#### Scenario: 一致但有提醒
- **WHEN** 策略一致性为 `ALIGNED`、账户风险通过，而 `R-CTX-016` 命中
- **THEN** 结论仍为 `ALIGNED`，另有一条紧凑区间的提醒

### Requirement: 知识库引用
有提醒时，预检的 `PretradeCheck` SHALL 带 `knowledge_refs`：本次加载的 `kb_version`，以及生成提醒的规则 ID 和它们引用的知识单元 ID（最多 20 个）。没有提醒时不带该字段。

#### Scenario: 引用随提醒给出
- **WHEN** 一份计划命中 `R-CTX-016`
- **THEN** `knowledge_refs.ids` 含 `R-CTX-016` 和它的知识单元，`kb_version` 等于本次加载的版本

### Requirement: 知识库不可用时预检照常
知识库加载或求值失败时，预检 SHALL 照常给出结论和风险部分，知识库部分记为不可用并写明原因，不带 `knowledge_refs`。

#### Scenario: 知识库文件损坏
- **WHEN** 知识库加载失败
- **THEN** 计划照常登记，知识库部分状态为 `UNAVAILABLE`
