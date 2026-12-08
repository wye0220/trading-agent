# trading-range

## Skill Name

`trading-range`

## Description

交易区间里的位置和做法：低买高卖、不在中部交易、紧凑区间不交易。

## Activation Conditions

`market-context` 判定为交易区间时。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `trend_state`
- `signal_is_doji`
- `at_range_extreme`
- `range_near_ema`
- `share_bars_below_ema`
- `share_bars_above_ema`
- `in_tight_trading_range`
- `time_et_minutes`
- `position_in_day_range`
- `est_win_prob`
- `stop_ticks`
- `target_ticks`

## Knowledge Dependencies

- 知识单元：`KU-RNG-RG-002`、`KU-NTC-RG-006`、`KU-NTC-RV-014`、`KU-RSK-RV-011`、`KU-RSK-RG-005`、`KU-NTC-RV-017`
- 思维模型：`MM-004`、`MM-008`
- 冲突：`C-020`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 判定价格在区间的位置：顶部、中部、底部。
3. 中部不做，尤其是十字星信号（`R-SET-006`）；中段时间的中部按 `R-CTX-017`。
4. 紧凑区间一律不做（`R-CTX-016`）。
5. 区间中部胜率按 50% 估，回报要约为风险两倍，交易者方程不为正就不做（`R-RISK-004`、`KU-RSK-RV-011`）。
6. 均线附近的区间里，棒线大部分在均线一侧时不做反向（`R-CTX-012`／`R-CTX-013`）。
7. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
8. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-SET-006` | 形态 | 交易区间中部的十字星不做 | 禁止多空 |
| `R-CTX-012` | 背景 | 均线附近的区间、棒线大部分在均线下方：不做多 | 禁止做多 |
| `R-CTX-013` | 背景 | 均线附近的区间、棒线大部分在均线上方：不做空 | 禁止做空 |
| `R-CTX-016` | 背景 | 紧凑交易区间里不交易 | 禁止多空 |
| `R-CTX-017` | 背景 | 一天中段且价格在当日区间中部时不交易 | 禁止多空 |
| `R-RISK-004` | 风险 | 交易者方程不为正：不交易 | 禁止多空 |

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
| `R-SET-006` | 3 | COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-CTX-012` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-013` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-016` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-017` | 6 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-RISK-004` | 11 | BOUNDARY 2、CONFLICT 3、COUNTER 2、EXTREME 1、MISSING 1、NORMAL 2 |

## Failure Modes

- 在区间中部追单。
- 在区间里用止损单追突破。
- 把区间里的楔形当作反转（区间里的楔形更像回撤）。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
