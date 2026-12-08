# market-context

## Skill Name

`market-context`

## Description

判断市场环境：趋势、交易区间、突破，以及当天的时段和日型；给出不宜交易的环境。

## Activation Conditions

每根 5 分钟 K 线收线后最先调用；人工计划预检的第一步。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `minutes_since_major_report`
- `spike_chase_long`
- `inside_larger_range`
- `spike_chase_short`
- `range_near_ema`
- `share_bars_below_ema`
- `share_bars_above_ema`
- `in_tight_trading_range`
- `time_et_minutes`
- `position_in_day_range`

## Knowledge Dependencies

- 知识单元：`KU-REG-TR-002`、`KU-REG-TR-010`、`KU-REG-RG-010`、`KU-REG-RV-001`、`KU-REG-RG-005`、`KU-PSY-RG-011`、`KU-NTC-RG-006`、`KU-NTC-RG-005`
- 思维模型：`MM-001`、`MM-004`、`MM-005`、`MM-008`
- 冲突：`C-001`、`C-010`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 拿不准时先假定是交易区间（`KU-REG-TR-010`），再看有没有趋势的证据。
3. 看时段：美东 11:30–13:30 的中段且价格在当日区间中部，按 `R-CTX-017` 不交易；开盘区间小于平均日波幅三分之一时进入突破模式（`KU-REG-RG-005`）。
4. 看是否处于紧凑交易区间（Python 判定），是则按 `R-CTX-016` 不交易，其余信号一律不看。
5. 看是否在重要报告之后的禁入时间内（`R-CTX-003`）。
6. 输出 `regime`；趋势还是区间只依据 5 分钟图，15／60 分钟背景只作说明，不作过滤（`C-001` 未解决）。
7. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
8. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-CTX-003` | 背景 | 重要报告发布后的一段时间不入场 | 禁止多空 |
| `R-CTX-010` | 背景 | 仍在较大区间内时，不在多头尖峰顶部追买 | 禁止做多 |
| `R-CTX-011` | 背景 | 仍在较大区间内时，不在空头尖峰底部追空 | 禁止做空 |
| `R-CTX-012` | 背景 | 均线附近的区间、棒线大部分在均线下方：不做多 | 禁止做多 |
| `R-CTX-013` | 背景 | 均线附近的区间、棒线大部分在均线上方：不做空 | 禁止做空 |
| `R-CTX-016` | 背景 | 紧凑交易区间里不交易 | 禁止多空 |
| `R-CTX-017` | 背景 | 一天中段且价格在当日区间中部时不交易 | 禁止多空 |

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
| `R-CTX-003` | 6 | BOUNDARY 1、CONFLICT 1、COUNTER 1、EXTREME 1、MISSING 1、NORMAL 1 |
| `R-CTX-010` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-011` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-012` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-013` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-016` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-017` | 6 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |

## Failure Modes

- 把 15／60 分钟的方向当作硬过滤（`C-001` 未解决，不能替原书裁决）。
- 在紧凑交易区间里仍然给出形态候选。
- 把太平洋时间的原书钟点直接当作美东时间。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
