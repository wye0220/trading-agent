# Spec Delta

## ADDED Requirements

### Requirement: 人工轨输出可引用知识库条目
`PretradeCheck`、`ScanExplanation`、`SessionReview` SHALL 接受可选字段 `knowledge_refs`：一组知识库 ID 加知识库版本。引用的每个 ID MUST 存在于该版本的知识库，版本 MUST 是这次调用加载的版本；任一条不成立，整条输出按"输出必须通过 schema 校验"的规则丢弃并记录。不带这个字段的旧输出仍然合法。

#### Scenario: 合法引用
- **WHEN** 一份 `PretradeCheck` 引用了当前加载版本里存在的两条规则
- **THEN** 校验通过，输出与引用一起保存

#### Scenario: 引用不存在的 ID
- **WHEN** 输出引用了一条知识库里没有的规则 ID
- **THEN** 输出被丢弃，记一条告警，扫描记录、订单和成交不受影响

#### Scenario: 旧格式输出
- **WHEN** 一份不含 `knowledge_refs` 的 `ScanExplanation` 送去校验
- **THEN** 校验通过

### Requirement: 上下文中的知识摘要
给人工轨解释调用的上下文 SHALL 只能带知识库条目的 ID、名称、结论性字段和验证状态，MUST NOT 带原书引用全文。知识摘要计入该调用的 token 预算，并且最先被裁掉。

#### Scenario: 预算紧张
- **WHEN** 加入知识摘要后上下文超出预算
- **THEN** 先移除知识摘要，核心字段保留，结果标明做过裁剪
