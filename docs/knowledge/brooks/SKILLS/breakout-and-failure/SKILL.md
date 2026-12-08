# breakout-and-failure

## Skill Name

`breakout-and-failure`

## Description

突破是否有坚持到底，还是失败；突破测试入场。

## Activation Conditions

价格越出区间、前一波段点或趋势线时。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `breakout_entry`
- `overlap_bars_at_ema`
- `breakout_entry_long`
- `breakout_bar_retrace_pct`
- `breakout_entry_short`
- `bull_breakout`
- `test_distance_ticks`
- `pullback_below_spike_start`
- `third_push`
- `bear_breakout`
- `pullback_above_spike_start`
- `spike_chase_long`
- `inside_larger_range`
- `spike_chase_short`

## Knowledge Dependencies

- 知识单元：`KU-BRK-RG-007`、`KU-FBO-RG-016`、`KU-FBO-RG-002`、`KU-STR-RV-005`、`KU-TRC-RG-005`
- 思维模型：`MM-005`
- 冲突：`C-008`、`C-018`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）
- Setup：`S-005`（突破回撤／突破测试）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 默认大部分突破失败（`KU-BRK-RG-007`），只在突破很强时顺突破方向。
3. 突破棒形成中回撤超过三分之二时不按突破方向入场（`R-TRG-008`／`R-TRG-009`）。
4. 仍在较大区间内时，不在尖峰顶部或底部追单（`R-CTX-010`／`R-CTX-011`）。
5. 突破之后等突破测试（`S-005`）。
6. 在失败突破处反向时，先查是否强趋势：强趋势里这是逆势，背景层禁止优先（`C-008`）。
7. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
8. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-SET-005` | 形态 | 均线附近三根以上大棒重叠时不做旗形突破 | 禁止多空 |
| `R-TRG-008` | 触发 | 多头突破棒形成中回撤超过三分之二时不按突破方向入场 | 禁止做多 |
| `R-TRG-009` | 触发 | 空头突破棒形成中回撤超过三分之二时不按突破方向入场 | 禁止做空 |
| `R-SET-017` | 形态 | 多头突破后的突破测试做多 | 做多候选 |
| `R-SET-018` | 形态 | 空头突破后的突破测试做空 | 做空候选 |
| `R-CTX-010` | 背景 | 仍在较大区间内时，不在多头尖峰顶部追买 | 禁止做多 |
| `R-CTX-011` | 背景 | 仍在较大区间内时，不在空头尖峰底部追空 | 禁止做空 |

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
| `R-SET-005` | 4 | BOUNDARY 2、COUNTER 1、NORMAL 1 |
| `R-TRG-008` | 4 | BOUNDARY 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-TRG-009` | 4 | BOUNDARY 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-SET-017` | 2 | COUNTER 1、NORMAL 1 |
| `R-SET-018` | 2 | COUNTER 1、NORMAL 1 |
| `R-CTX-010` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-CTX-011` | 5 | BOUNDARY 1、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `S-005` | 10 | BOUNDARY 2、CONFLICT 2、COUNTER 2、EXTREME 1、MISSING 1、NORMAL 2 |

## Failure Modes

- 每个突破都追。
- 在强趋势里把回撤当作失败突破反向。
- 均线附近三根以上大棒重叠时做旗形突破（`R-SET-005`）。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
