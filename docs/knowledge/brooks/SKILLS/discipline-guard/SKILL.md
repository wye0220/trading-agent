# discipline-guard

> 状态：框架版。知识依赖和决策规则在三本书蒸馏完成后填写；在那之前这个 Skill 只能输出 `insufficient_inputs` 或 WAIT 类结论。

## Skill Name

`discipline-guard`

## Description

针对三个纪律问题的提醒：下跌中反复抄底、盈利单过早卖出、拖延或扩大止损。

标记名与 `docs/glossary.md` 的纪律事件和 watch 规则一致：

| 用户的问题 | 对应标记 |
| --- | --- |
| 下跌中反复抄底 | `COUNTERTREND_BEFORE_CONFIRMATION`、`RETRY_WITHOUT_NEW_SETUP`、`COUNTERTREND_ADD`、`REENTRY_IN_COOLDOWN` |
| 盈利单过早卖出 | `EARLY_EXIT` |
| 延迟止损、扩大止损 | `STOP_DELAYED`、`STOP_WIDENED`、`STOP_MOVED_AWAY`、`NAKED_POSITION` |

## Activation Conditions

人工计划预检、watch 提醒和复盘时。

## Required Inputs

- 持仓与挂单快照
- 当日已完成的交易
- 当时的主导方向
- 计划的止损和目标

所有输入都由 Python 在决策时点计算，只含已收线、已可见的数据。缺哪一项就写进 `insufficient_inputs`。

## Knowledge Dependencies

待蒸馏后填写（知识单元和规则 ID）。

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步。
2. 按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 取适用的规则。
3. 对每条规则写出命中或未命中的可观察证据。
4. 输出结论、引用的 ID 和失效条件。

## Decision Rules

待蒸馏后填写。规则的数值一律是阈值对象，原书没有明确给出的标 `PARAMETER_TO_TEST`。

## Constraints

- 只引用知识库里存在的 ID。
- 不下单，不决定手数，不改风险上限。
- 结论不得强于输入能支持的程度；`UNVALIDATED` 规则只用于研究和纸面。

## Output Schema

`output.schema.json`，在 `allOf` 里引用公共部分 `trading-agent/knowledge/skill_output.schema.json`。

## Test Cases

待规则写好后，测试用例写进 `TEST_CASES.jsonl`，目标是本 Skill 依赖的规则。

## Failure Modes

- 输入缺失时仍给出方向判断。
- 把待回测参数说成原书阈值。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
