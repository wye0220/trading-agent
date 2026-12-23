# Spec Delta

## Purpose

规定由模型提案、由确定性回放打分的候选搜索：模型能看到什么、能提什么、尝试怎样计数、过哪两道门槛才成为候选，以及何时必须停止。

## ADDED Requirements

### Requirement: 有界的搜索循环
`evolve --search` SHALL 重复“模型提案、校验、回放、反馈”，直到达到任一停止条件：本次尝试数、模型调用数、时长、连续无有效提案的轮数、总尝试上限。停止原因 MUST 写入结果。搜索 MUST NOT 修改正式策略配置、风险配置、评测协议或 active 指针。

#### Scenario: 本次预算用完
- **WHEN** 本次已完成的回放达到 `max_trials_per_run`
- **THEN** 不再调用模型，停止原因为 `RUN_BUDGET`

#### Scenario: 没有产出
- **WHEN** 搜索结束时没有任何尝试通过两道门槛
- **THEN** 结果为 `NO_CANDIDATE`，报告仍列出全部尝试

### Requirement: 模型只看开发段
给模型的输入 SHALL 只由开发段内的 session、基线结果和尝试结果构建。向前验证段、胶囊、保留集和实时行情的任何数字、日期或通过与否 MUST NOT 出现在输入里。

#### Scenario: 聚类窗口
- **WHEN** 为搜索构建聚类
- **THEN** 每个聚类的证据日都在开发段内

#### Scenario: 向前验证没过
- **WHEN** 一次尝试过了开发段门槛但没过向前验证
- **THEN** 下一轮输入里它只有开发段结果，没有任何验证失败的提示

#### Scenario: 已有候选的合并结果
- **WHEN** 队列里的候选带有含向前验证段的效应估计
- **THEN** 输入只列出它的键和值，不含该估计

### Requirement: 输入去标识
输入 SHALL 由允许列表内的字段构成，MUST NOT 含日历日期、合约代码、绝对价格、session、交易或 setup 标识、账户信息、人工成交或原始 K 线。输入超过 token 上限且无法裁剪时 MUST 报错。

#### Scenario: 样例带有目标价
- **WHEN** 聚类样例里有日期、目标价和交易标识
- **THEN** 输入里没有这些值

### Requirement: 提案格式
模型输出 SHALL 通过 `SearchProposal` schema，每个提案只含聚类代号、一个键、新值、验证轨道、假设和代价。候选的其余字段 MUST 由系统填写。键 MUST 在策略的可改键白名单内，并能构造合法变体。不合格的提案 MUST 记录原因且不回放。

#### Scenario: 想改风险上限
- **WHEN** 提案的键是 `params.discipline.max_stops_per_day`
- **THEN** 提案被拒绝，原因 `NOT_WHITELISTED`，不发生回放

#### Scenario: 引用不存在的聚类
- **WHEN** 提案的聚类代号不在本轮输入里
- **THEN** 提案被拒绝，原因 `EVIDENCE_NOT_IN_CLUSTER`

#### Scenario: 重复提案
- **WHEN** 同一基线上已试过相同的键和值
- **THEN** 返回旧结果，状态 `DUPLICATE`，不回放也不计数

### Requirement: 模型无工具且可追溯
提案模型 MUST 在没有任何工具的情况下调用。每次调用 SHALL 记录提供方、实际模型标识、提示词摘要、输入摘要和原始回复。连续两次调用失败时搜索 SHALL 停止，原因 `MODEL_UNAVAILABLE`，已完成的尝试保留。

#### Scenario: 模型不可用
- **WHEN** 连续两次调用超时
- **THEN** 搜索停止，其他命令和盘中流程不受影响

### Requirement: 开发段门槛
每个有效提案 SHALL 只在开发段回放，并与基线逐日配对。通过条件 MUST 使用单侧置信下界，α 等于预登记的搜索 α 除以每条轨道的总尝试上限。`ALPHA_EXPANSION` 的下界 MUST 大于 0；`PRUNING_DEFENSIVE` 的下界 MUST 大于负的非劣效界，回撤改善达到预登记比例，且成交数不多于基线。两条轨道在额外滑点下 MUST 不劣于基线。

#### Scenario: 平均为正但不显著
- **WHEN** 一个 `ALPHA_EXPANSION` 尝试平均日差为正，置信下界小于 0
- **THEN** 状态为 `DEV_REJECTED`，不做向前验证

#### Scenario: 轨道标错
- **WHEN** 标为 `PRUNING_DEFENSIVE` 的尝试成交数多于基线
- **THEN** 状态为 `DEV_REJECTED`，原因 `TRACK_MISMATCH`

### Requirement: 向前验证门槛
只有通过开发段门槛的尝试 SHALL 做向前验证，每个尝试只看一次。`ALPHA_EXPANSION` 的平均日差 MUST 大于 0；`PRUNING_DEFENSIVE` 的平均日差 MUST 大于负的非劣效界且回撤不大于基线。通过后才写成候选并进队列。查看次数达到上限后 MUST NOT 再做向前验证。

#### Scenario: 两关都过
- **WHEN** 一次尝试先后通过开发段和向前验证
- **THEN** 生成一个来源为 `search` 的 `PROPOSED` 候选并入队，带 `model_id`

#### Scenario: 查看次数用完
- **WHEN** 同一段验证数据已被查看达到上限
- **THEN** 尝试状态为 `FORWARD_BUDGET_EXHAUSTED`，不回放验证段

### Requirement: 尝试计数不可重置
总尝试数 SHALL 按 scope、轨道和开发段内容累计，向前验证查看次数 SHALL 按 scope 和向前验证段内容累计。其他候选的效应估计用过同一段验证数据的，MUST 计入查看次数。更换或重建基线 MUST NOT 清零。上限用完后相应轨道 MUST 停止搜索。

#### Scenario: 重建基线
- **WHEN** 某轨道已尝试 60 次，之后用同样的数据重新冻结基线
- **THEN** 该轨道还剩 40 次

#### Scenario: 总上限用完
- **WHEN** 两条轨道的总尝试数都达到上限
- **THEN** 命令不调用模型，结果 `SEARCH_BUDGET_EXHAUSTED`

### Requirement: 中断后续跑
每次尝试的状态 SHALL 在回放前后持久化。再次运行时 MUST 先完成中断的尝试，同一尝试 MUST NOT 重复计数。同一 scope 同时只能有一个搜索在运行。

#### Scenario: 回放中途被终止
- **WHEN** 进程在一次回放中退出，之后重新运行
- **THEN** 先重跑这次尝试，最终只计一次

#### Scenario: 并发运行
- **WHEN** 另一个搜索持有运行锁
- **THEN** 本次退出，状态 `LOCKED`

### Requirement: 搜索报告
每次搜索 SHALL 生成报告，列出每个尝试的改动、来源模型、开发段结果、向前验证结果、状态，以及累计尝试数和剩余额度。平均日差低于现有确认窗最小可检出效应的候选 MUST 标明。报告 MUST 说明结果来自选择过程，不是盈利证据。

#### Scenario: 效应过小
- **WHEN** 候选的向前验证日差低于功效报告的最小可检出效应
- **THEN** 报告标明现有确认窗检不出它
