# reversal

## Skill Name

`reversal`

## Description

评估趋势反转的证据是否足够：趋势线突破、反向推动、测试极点、强信号棒。下跌中想抄底时必须先过这一关。

## Activation Conditions

出现逆势想法时，尤其是下跌中想抄底时。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `countertrend_long`
- `trendline_broken`
- `extreme_tested`
- `strong_reversal_bar`
- `countertrend_short`
- `reversal_long`
- `signal_mid_ticks`
- `prev_low_ticks`
- `reversal_short`
- `prev_high_ticks`
- `signal_bar_closed`
- `entry_by_stop`
- `reversal_trade`
- `signal_timeframe_minutes`
- `reversal_attempt_no`
- `prior_overlap_pct`
- `entry_beyond_both_bars`
- `trend_state`
- `bull_followthrough_bars`
- `bear_followthrough_bars`
- `consecutive_bear_trend_bars`
- `big_bear_trend_bars`
- `consecutive_bull_trend_bars`
- `big_bull_trend_bars`
- `countertrend_trades_today`
- `prev_month_net_r`
- `reversal_plan`

## Knowledge Dependencies

- 知识单元：`KU-REV-RV-013`、`KU-REV-RV-048`、`KU-REV-TR-006`、`KU-REV-RV-027`、`KU-NTC-RV-016`、`KU-NTC-RV-008`、`KU-REV-RG-014`
- 思维模型：`MM-007`、`MM-009`
- 冲突：`C-002`、`C-014`、`C-015`、`C-016`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 逐项登记四个条件：有趋势、逆势运动强势突破趋势线、测试原极点、强反转棒（`KU-REV-RV-048`）。缺一项就是 `EARLY_UNCONFIRMED`。
3. 逆势前提只认趋势线突破后的回撤（`C-002`，用户决定的严格版本）。
4. 强趋势里只做二次入场（`R-TRG-004`／`R-TRG-005`），等信号棒收盘、用止损单入场（`R-TRG-001`／`R-TRG-002`）。
5. 反转信号只取自 5 分钟图（`R-TRG-003`）。
6. 查风险层：当日逆势笔数（`R-RISK-002`／`R-RISK-003`）、上月是否净亏损（`R-RISK-006`）。
7. `countertrend_allowed` 只有在以上全部满足时为 `true`；即便如此，逆势单只按刮头皮管理（交给 `trade-management`）。
8. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
9. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-SET-001` | 形态 | 逆势做多须先有趋势线强势突破并测试低点 | 禁止做多 |
| `R-SET-002` | 形态 | 逆势做空须先有趋势线强势突破并测试高点 | 禁止做空 |
| `R-SET-003` | 形态 | 多头反转棒与前一棒重叠过多时不做多头反转 | 禁止做多 |
| `R-SET-004` | 形态 | 空头反转棒与前一棒重叠过多时不做空头反转 | 禁止做空 |
| `R-TRG-001` | 触发 | 逆势做多须等信号棒收盘并用止损单入场 | 禁止做多 |
| `R-TRG-002` | 触发 | 逆势做空须等信号棒收盘并用止损单入场 | 禁止做空 |
| `R-TRG-003` | 触发 | 反转信号不取自 1 分钟图 | 禁止多空 |
| `R-TRG-004` | 触发 | 强趋势中逆势做多只做二次入场 | 禁止做多 |
| `R-TRG-005` | 触发 | 强趋势中逆势做空只做二次入场 | 禁止做空 |
| `R-TRG-006` | 触发 | 重叠超过 75% 的反转棒，入场须超出两根棒 | 禁止多空 |
| `R-CTX-001` | 背景 | 强空头趋势中，多头坚持到底不足时不做多 | 禁止做多 |
| `R-CTX-002` | 背景 | 强多头趋势中，空头坚持到底不足时不做空 | 禁止做空 |
| `R-CTX-004` | 背景 | 顺势动能太强时不首次逆势做多 | 禁止做多 |
| `R-CTX-005` | 背景 | 顺势动能太强时不首次逆势做空 | 禁止做空 |
| `R-RISK-002` | 风险 | 当日逆势交易已达上限时不再逆势做多 | 禁止做多 |
| `R-RISK-003` | 风险 | 当日逆势交易已达上限时不再逆势做空 | 禁止做空 |
| `R-RISK-006` | 风险 | 上月人工轨净亏损时不做反转交易 | 禁止多空 |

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
| `R-SET-001` | 6 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-SET-002` | 5 | BOUNDARY 1、COUNTER 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-SET-003` | 4 | BOUNDARY 1、COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-SET-004` | 4 | BOUNDARY 1、COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-TRG-001` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |
| `R-TRG-002` | 2 | COUNTER 1、NORMAL 1 |
| `R-TRG-003` | 3 | COUNTER 1、NORMAL 1、UNSEEN 1 |
| `R-TRG-004` | 5 | BOUNDARY 1、CONFLICT 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-TRG-005` | 4 | BOUNDARY 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-TRG-006` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |
| `R-CTX-001` | 7 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-CTX-002` | 7 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1、UNSEEN 1 |
| `R-CTX-004` | 7 | BOUNDARY 3、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-005` | 7 | BOUNDARY 3、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-RISK-002` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-RISK-003` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-RISK-006` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |

## Failure Modes

- 把趋势中的第一个反转尝试当作反转（80% 的反转失败，`KU-NTC-RV-016`）。
- 认为“跌得太多”就抄底。
- 把第四节的草案形态（高潮反转、MTR、楔形）当作已确认的规则（`C-014`–`C-016` 未解决）。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
