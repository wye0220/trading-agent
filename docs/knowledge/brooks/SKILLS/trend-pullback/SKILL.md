# trend-pullback

## Skill Name

`trend-pullback`

## Description

趋势中的顺势回撤入场：均线处的高点 2／低点 2、第一次回撤、均线缺口、微型通道第一次突破、楔形旗形。

## Activation Conditions

总在场内方向明确、出现向均线或趋势线的回撤时。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `high2_long`
- `prior_bull_strength`
- `low2_short`
- `prior_bear_strength`
- `trend_state`
- `at_ema`
- `signal_bar_bull`
- `near_channel_top`
- `signal_bar_bear`
- `near_channel_bottom`
- `first_pullback`
- `pullback_ended`
- `after_buy_climax`
- `after_sell_climax`
- `bars_above_ema`
- `first_ema_touch`
- `close_below_ema_ticks`
- `pullback_bar_small_bear`
- `bars_below_ema`
- `close_above_ema_ticks`
- `pullback_bar_small_bull`
- `bull_microchannel_bars`
- `first_microchannel_break`
- `at_range_top`
- `bear_microchannel_bars`
- `at_range_bottom`
- `first_ma_gap_bar`
- `ma_gap_attempt`
- `after_strong_reversal`
- `sideways_bars`
- `countertrend_pushes`
- `wedge_bars`
- `wedge_signal_bar_ok`
- `steep_wedge`
- `second_entry`
- `wedge_attempt`
- `better_than_first_entry`

## Knowledge Dependencies

- 知识单元：`KU-ENT-RV-022`、`KU-ENT-TR-015`、`KU-ENT-TR-019`、`KU-TRC-TR-001`、`KU-TRC-RG-015`、`KU-PSY-RG-009`、`KU-ENT-RG-027`
- 思维模型：`MM-002`、`MM-007`
- 冲突：`C-017`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）
- Setup：`S-001`（趋势中均线处的高点 2／低点 2）、`S-002`（强趋势第一次回撤（第一次趋势线突破））、`S-003`（均线缺口：强趋势远离均线 20 根后第一次触及均线）、`S-004`（微型通道第一次突破：高点 1／低点 1）、`S-006`（第一均线缺口棒）、`S-007`（楔形旗形（三推回撤））

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 先确认 `always-in` 的方向，只找同方向的回撤。
3. 对照 Setup 的成立条件，列出已满足和缺少的条件；信号棒要是顺向趋势棒，十字星通常不合格（`KU-ENT-RV-022`）。
4. 高点 2／低点 2 需要先有早期强势（`R-SET-007`／`R-SET-008`），不在每个高点 2 机械入场（`KU-PSY-RG-009`）。
5. 二次入场的价格比第一次更好时怀疑是陷阱（`R-TRG-007`）。
6. 把背景层、风险层的禁止一并列出；形态成立不等于可以入场。
7. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
8. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-SET-007` | 形态 | 高点 2 做多需要先有早期强势 | 禁止做多 |
| `R-SET-008` | 形态 | 低点 2 做空需要先有早期强势 | 禁止做空 |
| `R-SET-009` | 形态 | 多头趋势中均线处的高点 2 做多 | 做多候选 |
| `R-SET-010` | 形态 | 空头趋势中均线处的低点 2 做空 | 做空候选 |
| `R-SET-011` | 形态 | 强多头趋势第一次回撤做多 | 做多候选 |
| `R-SET-012` | 形态 | 强空头趋势第一次反弹做空 | 做空候选 |
| `R-SET-013` | 形态 | 强多头 20 根以上在均线上方后，第一次触及均线做多 | 做多候选 |
| `R-SET-014` | 形态 | 强空头 20 根以上在均线下方后，第一次触及均线做空 | 做空候选 |
| `R-SET-015` | 形态 | 多头微型通道第一次跌破前一棒低点后的高点 1 做多 | 做多候选 |
| `R-SET-016` | 形态 | 空头微型通道第一次突破前一棒高点后的低点 1 做空 | 做空候选 |
| `R-SET-019` | 形态 | 强多头趋势中第一均线缺口棒做多 | 做多候选 |
| `R-SET-020` | 形态 | 强空头趋势中第一均线缺口棒做空 | 做空候选 |
| `R-SET-021` | 形态 | 多头趋势中楔形多头旗形做多 | 做多候选 |
| `R-SET-022` | 形态 | 空头趋势中楔形空头旗形做空 | 做空候选 |
| `R-TRG-007` | 触发 | 二次入场价优于首次入场价时不做 | 禁止多空 |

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
| `R-SET-007` | 3 | COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-SET-008` | 3 | COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-SET-009` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-010` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-011` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-012` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-013` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-014` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-015` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-016` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-019` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-020` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-021` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-022` | 2 | COUNTER 1、NORMAL 1 |
| `R-TRG-007` | 2 | COUNTER 1、NORMAL 1 |
| `S-001` | 10 | BOUNDARY 2、CONFLICT 2、COUNTER 2、EXTREME 1、MISSING 1、NORMAL 2 |
| `S-002` | 9 | BOUNDARY 2、CONFLICT 1、COUNTER 2、EXTREME 1、MISSING 1、NORMAL 2 |
| `S-003` | 11 | BOUNDARY 4、CONFLICT 1、COUNTER 2、MISSING 2、NORMAL 2 |
| `S-004` | 9 | BOUNDARY 2、CONFLICT 1、COUNTER 2、MISSING 1、NORMAL 2、UNSEEN 1 |
| `S-006` | 13 | BOUNDARY 4、CONFLICT 2、COUNTER 3、EXTREME 1、MISSING 1、NORMAL 2 |
| `S-007` | 14 | BOUNDARY 5、CONFLICT 2、COUNTER 3、EXTREME 1、MISSING 1、NORMAL 2 |

## Failure Modes

- 逆着总在场内方向找“回撤”。
- 形态只差一个条件时说成已成立。
- 1 分钟图上的回撤当作入场理由（`C-010`：1m 只能细化 5 分钟架构的入场时机）。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
