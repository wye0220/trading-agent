# always-in

## Skill Name

`always-in`

## Description

判断总在场内方向：如果必须马上持有多头或空头，几率略高的是哪一边。

## Activation Conditions

环境判断之后、任何入场判断之前。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `always_in`
- `has_higher_low`
- `has_lower_high`
- `bars_below_ema_last10`
- `bars_above_ema_last10`

## Knowledge Dependencies

- 知识单元：`KU-AID-RV-001`、`KU-AID-RV-002`、`KU-AID-RV-005`、`KU-AID-TR-001`、`KU-AID-TR-002`、`KU-AID-RV-004`、`KU-NTC-RV-016`
- 思维模型：`MM-001`、`MM-005`、`MM-011`
- 冲突：`C-001`、`C-019`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 从 5 分钟图判断：近期强趋势棒的方向和坚持到底、收盘多在均线哪一侧（`KU-AID-RV-001`）。
3. 翻转至少要两根连续强趋势棒，关键看坚持到底棒的收盘（`KU-AID-RV-002`）。
4. 近 10 根中 7 根以上收在均线一侧时，不做反向（`R-CTX-014`／`R-CTX-015`）。
5. 判断不了就输出 `UNCLEAR`，不猜方向。
6. 持仓中逆向运动超出计划的正常回撤时，提示“可能是趋势已反转而不是回撤”（`KU-AID-RV-005`）。
7. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
8. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-CTX-006` | 背景 | 总在场内为多时不做空 | 禁止做空 |
| `R-CTX-007` | 背景 | 总在场内为空时不做多 | 禁止做多 |
| `R-CTX-008` | 背景 | 没有更高低点不做多 | 禁止做多 |
| `R-CTX-009` | 背景 | 没有更低高点不做空 | 禁止做空 |
| `R-CTX-014` | 背景 | 近 10 根中 7 根以上收在均线下方时不做多 | 禁止做多 |
| `R-CTX-015` | 背景 | 近 10 根中 7 根以上收在均线上方时不做空 | 禁止做空 |

## Constraints

- 只引用知识库里存在的 ID。
- 不下单，不决定手数，不改风险上限；项目内结论以 Python 的 `signal_status`、`risk_status` 为准。
- 结论不得强于输入能支持的程度；`UNVALIDATED` 规则只用于研究和纸面。
- 待回测参数（`PARAMETER_TO_TEST`）不得说成原书阈值。
- 信号只取自 5 分钟图；1 分钟图只能细化已成立架构的入场时机（`C-010`）。

## Output Schema

`output.schema.json`，在 `allOf` 里引用公共部分 `trading-agent/knowledge/skill_output.schema.json`。

## Test Cases

`TEST_CASES.jsonl` 里以本 Skill 依赖的规则和 Setup 为目标的用例，用 `knowledge validate` 按规则表重新推一遍：

| 目标 | 用例数 | 类别 |
| --- | --- | --- |
| `R-CTX-006` | 6 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-CTX-007` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-008` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-009` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-014` | 6 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-015` | 6 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |

## Failure Modes

- 方向不明时仍给出 `BULL` 或 `BEAR`。
- 只看最近一两根棒（`KU-AID-RG-001`）。
- 用新闻或评论支持方向判断。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
