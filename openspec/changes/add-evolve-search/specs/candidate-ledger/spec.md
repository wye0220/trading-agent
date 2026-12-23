# Spec Delta

## MODIFIED Requirements

### Requirement: α 额度统计
系统 SHALL 按 scope 和假设家族统计开发尝试数、已登记和已消耗的正式检验数，以及余下的 α。它 SHALL 同时列出搜索的累计尝试数和余额，以及该 scope 的向前验证查看次数和余额；搜索尝试 MUST NOT 占用正式检验的 α。登记正式检验 MUST 在额度用完时被拒绝。首次查看结果后该检验记为已消耗。

#### Scenario: 额度用完
- **WHEN** 一个家族已登记 5 次正式检验，上限为 5
- **THEN** 第 6 次登记被拒绝，错误码 `ALPHA_EXHAUSTED`

#### Scenario: 搜索之后查看统计
- **WHEN** 某轨道已完成 20 次搜索尝试，没有登记正式检验
- **THEN** 统计显示搜索尝试 20 次，正式检验的 α 余额不变
