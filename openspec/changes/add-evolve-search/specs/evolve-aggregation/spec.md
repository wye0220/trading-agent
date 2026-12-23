# Spec Delta

## MODIFIED Requirements

### Requirement: 归纳输入入队
对每个 `PROMOTABLE` 聚类，系统 SHALL 把归纳输入放进解释队列（类型 `Candidate`），超过 token 预算的不入队。聚合 MUST NOT 自行调用模型；模型提案只发生在 `evolve --search`，且不使用这些归纳输入。

#### Scenario: 入队
- **WHEN** 一个聚类可升级且输入在预算内
- **THEN** 解释队列里有一条对应的 `PENDING` 请求，重复运行不重复入队

#### Scenario: 周度聚合不调用模型
- **WHEN** 运行不带 `--search` 的 `evolve`
- **THEN** 没有任何模型调用，结果与没有搜索功能时相同
