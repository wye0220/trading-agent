# trading-knowledge-base Specification

## Purpose

把交易书籍蒸馏成带出处、带验证状态、可机器校验的结构化知识库，供人工轨的解释和纪律提醒引用，也供以后的策略规则开发挑选。知识库只是参考资料，不出交易信号，也不提供绩效证据。

## Requirements

### Requirement: 原书登记与存放
每本原书 SHALL 在来源登记里有一条记录：书名、作者、版本、文件 sha256、页码体系（印刷页或电子版位置）和存放路径。原书文件 MUST 放在项目之外的 `books_root` 下，MUST NOT 提交进仓库。

#### Scenario: 登记一本书
- **WHEN** 用户把一本书的文件放进 `books_root` 并登记
- **THEN** 来源登记里有它的 sha256 和页码体系，仓库里没有这个文件

#### Scenario: 文件内容变了
- **WHEN** 已登记的书的文件 sha256 与登记值不一致
- **THEN** 校验失败，指出这本书，引用这本书的知识单元不得发布新版本

### Requirement: 阅读进度台账
每本书的每一章 SHALL 在进度台账里有一个状态：`UNPROCESSED`、`IN_PROGRESS`、`PROCESSED`、`UNPARSEABLE`。`UNPARSEABLE` MUST 写明原因（如扫描图无法识别）。章节 MUST NOT 被跳过不记。

#### Scenario: 无法解析的图表
- **WHEN** 某章的一张图表无法提取含义
- **THEN** 台账里该章标出这张图表和原因，没有知识单元声称来自这张图表

#### Scenario: 原文未到
- **WHEN** 某本书还没有登记文件
- **THEN** 它的所有章节都是 `UNPROCESSED`，知识库里没有出处指向它的条目

### Requirement: 每条知识都有可核对的出处
每个知识单元、规则和 Setup SHALL 至少有一条出处：登记过的书、章节和页码或位置。原文引用 MUST 不超过 300 个字符，其余用转述。没有原书出处的内容 MUST 标为 `AI_DERIVED`，并列出它依据的条目 ID。

#### Scenario: 缺出处
- **WHEN** 一个知识单元没有出处，也没有标 `AI_DERIVED`
- **THEN** 校验失败

#### Scenario: 引用过长
- **WHEN** 一条出处的原文引用超过 300 个字符
- **THEN** 校验失败

#### Scenario: 出处指向未登记的书
- **WHEN** 出处里的书不在来源登记中
- **THEN** 校验失败

### Requirement: 知识单元的类型和字段
知识单元 SHALL 属于固定类型之一：`FACT`、`PRINCIPLE`、`HEURISTIC`、`MENTAL_MODEL`、`PATTERN`、`DECISION_RULE`、`PROCEDURE`、`EXCEPTION`、`RISK`、`HYPOTHESIS`，并属于十五个交易分类之一（市场环境到禁止交易条件）。字段 MUST 符合知识单元的 JSON Schema，多出未定义的字段不合法。

#### Scenario: 未知类型
- **WHEN** 一个知识单元的类型不在枚举里
- **THEN** 校验失败

### Requirement: 阈值必须标明来源
规则和 Setup 里的每个数值阈值 SHALL 标为 `AUTHOR_STATED`（原书明确给出，附出处）或 `PARAMETER_TO_TEST`（待回测参数）。`PARAMETER_TO_TEST` 的阈值 MUST NOT 在任何输出里被表述为事实。

#### Scenario: 无标记的阈值
- **WHEN** 一条规则里有数值阈值却没有来源标记
- **THEN** 校验失败

#### Scenario: 声称原书给出却没有出处
- **WHEN** 一个阈值标为 `AUTHOR_STATED` 但没有出处
- **THEN** 校验失败

### Requirement: 规则格式与优先级
决策规则 SHALL 包含规则 ID、名称、目标、优先级层级、必需输入、背景、前提、触发、动作、失效、例外、风险、预期结果、出处和验证状态。优先级层级 MUST 是 `RISK`、`CONTEXT`、`SETUP`、`TRIGGER`、`EXECUTION` 之一，高层级的禁止 MUST 压过低层级的允许。

#### Scenario: 风险层否决
- **WHEN** 同一场景下 `SETUP` 层规则给出入场、`RISK` 层规则给出禁止
- **THEN** 按规则表推出的结论是 `NO_TRADE`，并列出那条 `RISK` 规则

#### Scenario: 必需输入缺失
- **WHEN** 一条规则的必需输入在场景里缺失
- **THEN** 这条规则的结论是 `INSUFFICIENT_INPUT`，不得给出入场

### Requirement: Setup 记录
每个交易 Setup SHALL 包含用户列出的全部字段（背景、条件、入场区和触发、入场价、止损、止盈、移动止损、仓位、失效、再入场条件、最多尝试次数、禁止条件、出处、可量化特征、回测参数、验证状态）。仓位字段 MUST 只写计算方法，不写手数。回测结果字段在没有运行项目回放之前 MUST 为 `NOT_RUN`。

#### Scenario: 未回测的 Setup
- **WHEN** 一个 Setup 没有项目回放的运行记录
- **THEN** 它的回测结果是 `NOT_RUN`，不含任何胜率、盈亏比或期望值数字

### Requirement: 验证状态分级
验证状态 SHALL 分别记录五个维度：逻辑正确性、来源忠实度、实际有效性、可重复性和泛化能力。实际有效性在没有项目评测证据时 MUST 为 `UNVALIDATED`。知识库 MUST NOT 自行把它改成别的值。

#### Scenario: 测试用例全部通过
- **WHEN** 一条规则的测试用例全部通过
- **THEN** 它的逻辑正确性可以标为 `LOGIC_CHECKED`，实际有效性仍是 `UNVALIDATED`

#### Scenario: 手工改成已验证
- **WHEN** 某条规则的实际有效性被改成 `UNVALIDATED` 以外的值，却没有引用项目评测报告
- **THEN** 校验失败

### Requirement: 重要规则的测试用例
每条优先级为 `RISK` 或 `CONTEXT` 的规则，以及每个 Setup，SHALL 至少有正常、边界、反例、冲突和输入缺失五类测试用例。测试用例的输入 MUST 是结构化特征或手写 K 线，不得含 2024-12-31 之后的真实行情。

#### Scenario: 测试类别不全
- **WHEN** 一条 `RISK` 规则缺少输入缺失测试
- **THEN** 校验失败并列出缺的类别

#### Scenario: 用例结论可复现
- **WHEN** 对同一份知识库版本把测试用例的输入按规则表重新推一遍
- **THEN** 结论与用例里的期望结论一致

### Requirement: 冲突登记
同一概念在不同书、不同章或与项目策略规格之间说法不一致时，SHALL 在冲突矩阵里登记双方出处、分歧所在、可能的原因（环境、目标或假设不同）和处理结论。没法解决的 MUST 标 `UNRESOLVED`，MUST NOT 按多数意见拍板。

#### Scenario: 与策略规格不一致
- **WHEN** 原书对楔形的描述与 `docs/strategy-spec.md` 4.7 的草案不同
- **THEN** 冲突矩阵里有一条记录，引用两边的出处

### Requirement: 版本与变更记录
知识库 SHALL 有版本号，内容摘要由全部条目文件的规范化内容算出。每次改动 MUST 在变更记录里写明改了哪些 ID、原因和依据；旧版本条目保留，不得原地覆盖。单个失败案例 MUST NOT 作为修改规则的唯一依据。

#### Scenario: 修改一条规则
- **WHEN** 一条规则的触发条件被修改
- **THEN** 规则版本加一，旧版本保留，变更记录有对应条目，知识库摘要改变

#### Scenario: 只凭一个案例
- **WHEN** 变更记录给出的依据只有一个交易案例
- **THEN** 校验失败

### Requirement: Agent 提示词与 Skills 的约束
从知识库生成的系统提示词和每个 Skill SHALL 声明：只引用知识库里存在的 ID；信号、风控、手数和盈亏由 Python 决定，模型只解释和提醒；输入不足时给 `WAIT` 或 `INSUFFICIENT_INPUT`；规则验证状态为 `UNVALIDATED` 时只用于研究和纸面。Skill 的输出 MUST 有 JSON Schema。

#### Scenario: 提示词引用了不存在的 ID
- **WHEN** 提示词或 Skill 文件里出现知识库没有的规则 ID
- **THEN** 校验失败

#### Scenario: Skill 缺输出 schema
- **WHEN** 某个 Skill 目录没有输出 schema
- **THEN** 校验失败

### Requirement: 校验命令
系统 SHALL 提供一个确定性的校验命令，对知识库目录跑上述全部检查，全部通过时返回 0，否则返回非 0 并列出每条失败及所在文件和 ID。命令 MUST NOT 读取运行库、行情或保留集。

#### Scenario: 全部通过
- **WHEN** 对一份合规的知识库运行校验命令
- **THEN** 退出码为 0，输出知识库版本和摘要

#### Scenario: 有错误
- **WHEN** 知识库里有一条引用指向不存在的 ID
- **THEN** 退出码非 0，输出指出文件、ID 和错误类别
