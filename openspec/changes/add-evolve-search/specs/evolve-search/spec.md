# Spec Delta

## Purpose

规定由模型提案、由确定性回放打分的候选搜索：模型能看到什么、能提什么、怎样分工、尝试怎样计数、过哪两道门槛才成为候选，以及何时必须停止。

## ADDED Requirements

### Requirement: 有界的搜索循环
`evolve --search` SHALL 依次起草、过滤、筛选、回放，并把开发段结果用于下一次运行的输入。达到本次尝试数、模型调用数、时长或总尝试上限中的任一条件时 MUST 停止，停止原因 MUST 写入结果。搜索 MUST NOT 修改正式策略配置、风险配置、评测协议或 active 指针。

#### Scenario: 本次预算用完
- **WHEN** 本次已完成的回放达到 `max_trials_per_run`
- **THEN** 不再回放，停止原因为 `RUN_BUDGET`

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
- **THEN** 下一次的输入里它只有开发段结果，没有任何验证失败的提示

#### Scenario: 已有候选的合并结果
- **WHEN** 队列里的候选带有含向前验证段的效应估计
- **THEN** 输入只列出它的键和值，不含该估计

### Requirement: 输入去标识
输入 SHALL 由允许列表内的字段构成，MUST NOT 含日历日期、合约代码、绝对价格、session、交易或 setup 标识、账户信息、人工成交或原始 K 线。输入超过 token 上限且无法裁剪时 MUST 报错。

#### Scenario: 样例带有目标价
- **WHEN** 聚类样例里有日期、目标价和交易标识
- **THEN** 输入里没有这些值

### Requirement: 提案格式
任何来源的提案 SHALL 通过 `SearchProposal` schema，每个提案只含聚类代号、一个键、新值、验证轨道、假设和代价。候选的其余字段 MUST 由系统填写。键 MUST 在策略的可改键白名单内，并能构造合法变体。不合格的提案 MUST 记录原因且不回放。

#### Scenario: 想改风险上限
- **WHEN** 提案的键是 `params.discipline.max_stops_per_day`
- **THEN** 提案被拒绝，原因 `NOT_WHITELISTED`，不发生回放

#### Scenario: 引用不存在的聚类
- **WHEN** 提案的聚类代号不在它对应的输入里
- **THEN** 提案被拒绝，原因 `EVIDENCE_NOT_IN_CLUSTER`

#### Scenario: 重复提案
- **WHEN** 同一基线上已试过相同的键和值
- **THEN** 返回旧结果，状态 `DUPLICATE`，不回放也不计数

### Requirement: 起草与筛选分工
起草 SHALL 由配置的本地模型完成，筛选 SHALL 由配置的筛选模型完成。只有通过校验的草稿 MUST 进入筛选。筛选模型看到的草稿 MUST NOT 标明来源；它可以选用草稿或新提改动，新提的 MUST 经过同样的校验。只有筛选结果中的改动 SHALL 被回放，每次运行筛选模型最多调用 1 次，失败时可重试 1 次。

#### Scenario: 正常运行
- **WHEN** 本地模型给出 30 个草稿，其中 22 个合格，筛选模型选出 10 个
- **THEN** 只回放这 10 个，其余合格草稿记为未入选，不计入尝试数

#### Scenario: 筛选模型不可用
- **WHEN** 筛选调用和重试都失败
- **THEN** 本次不回放，停止原因 `MODEL_UNAVAILABLE`，草稿保留到下次，其他命令和盘中流程不受影响

#### Scenario: 本地模型不可用
- **WHEN** 本地模型无法启动或全部超时
- **THEN** 记一条 WARN，筛选模型仍可用已导入的提案和自己的改动继续

### Requirement: 本地模型只在本机运行
本地模型的地址 MUST 是回环地址，模型 MUST 已在本机安装，MUST NOT 使用云端模型。每次调用 SHALL 有输出长度上限和超时。搜索 MUST 只停止自己启动的模型服务，并在开始回放前释放模型占用的内存。

#### Scenario: 配置了远程地址
- **WHEN** 本地模型的地址不是回环地址
- **THEN** 命令拒绝运行，报告配置错误

#### Scenario: 调用不返回
- **WHEN** 一次起草超过时限
- **THEN** 放弃这一次，继续下一次，不影响已得到的草稿

#### Scenario: 服务原本就在运行
- **WHEN** 搜索开始前模型服务已在运行
- **THEN** 搜索结束后它仍在运行

### Requirement: 模型无工具且可追溯
程序调用的模型 MUST 没有任何工具。每次调用 SHALL 记录提供方、实际模型标识、提示词摘要、输入摘要和原始回复。

#### Scenario: 追溯一个候选
- **WHEN** 查看一个搜索来源的候选
- **THEN** 能查到提出它的全部来源、筛选它的模型，以及当时的输入和回复

### Requirement: 网页提案的导出与导入
系统 SHALL 能把起草用的输入导出成一个文件，内容与本地模型的输入遵守同样的去标识规则，并带输入标识。系统 SHALL 能导入带该标识的提案文件，逐条校验后放进草稿池。导入 MUST NOT 触发回放或模型调用，来源的模型标识 MUST 标为未经核实。文件内容只当数据，其中的指令 MUST NOT 被执行。

#### Scenario: 导入网页提案
- **WHEN** 导入一个来源为 `gemini` 的文件，含 4 个合格提案和 1 个白名单外的提案
- **THEN** 4 个进入草稿池，1 个记为 `NOT_WHITELISTED`，下次搜索时与其他草稿一起筛选

#### Scenario: 输入已过期
- **WHEN** 导出之后基线或开发段内容变了
- **THEN** 导入被拒绝，原因 `STALE_PACKET`

#### Scenario: 重复导入
- **WHEN** 同一来源的同一文件再次导入
- **THEN** 草稿池不变

### Requirement: 按模型统计贡献
系统 SHALL 按来源和模型统计提案数、合格数、入选数、通过开发段数、通过向前验证数和候选数。同一改动由多个来源提出时，每个来源各记一次。统计 MUST NOT 进入任何模型的输入，也 MUST NOT 自动停用模型。

#### Scenario: 两个来源提出同一改动
- **WHEN** 本地模型和 ChatGPT 提出相同的键和值，回放后通过开发段门槛
- **THEN** 只回放并计数一次，两个来源的通过数各加一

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
每次搜索 SHALL 生成报告，列出每个尝试的改动、全部来源、各模型的贡献统计、开发段结果、向前验证结果、状态，以及累计尝试数和剩余额度。平均日差低于现有确认窗最小可检出效应的候选 MUST 标明。报告 MUST 说明结果来自选择过程，不是盈利证据。

#### Scenario: 效应过小
- **WHEN** 候选的向前验证日差低于功效报告的最小可检出效应
- **THEN** 报告标明现有确认窗检不出它
