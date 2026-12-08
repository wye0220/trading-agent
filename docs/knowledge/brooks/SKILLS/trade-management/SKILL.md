# trade-management

## Skill Name

`trade-management`

## Description

持仓中的止损移动、部分止盈和离场判断；区分顺势波段单和逆势刮头皮单。

## Activation Conditions

已有持仓时每根 K 线收线后。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `stop_ticks`
- `target_ticks`
- `est_win_prob`
- `in_position`
- `exit_requested`
- `stop_hit`
- `target_hit`
- `opposite_signal`
- `countertrend_position`
- `stop_tightened`
- `entry_bar_closed`
- `stop_ticks_current`
- `stop_ticks_planned`
- `adverse_ticks_beyond_planned_stop`
- `with_trend_second_entry_signal`

## Knowledge Dependencies

- 知识单元：`KU-EXT-RV-017`、`KU-EXT-RV-019`、`KU-EXT-RG-017`、`KU-EXT-RG-019`、`KU-EXT-RV-013`、`KU-RSK-TR-010`、`KU-EXT-RV-001`、`KU-EXT-RG-023`
- 思维模型：`MM-006`、`MM-010`、`MM-011`
- 冲突：`C-005`、`C-006`、`C-007`、`C-011`、`C-012`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 区分持仓类型：顺势波段单还是逆势刮头皮单（入场前已经决定，入场后不改目标，`KU-EXT-RV-013`）。
3. 逆势单遇到顺原趋势的第二次入场信号就离场（`R-EXE-005`）。
4. 顺势波段单持有并经历回撤；只在止损、目标、强反向信号或收盘时离场，其他离场标 `EARLY_EXIT`（`R-EXE-001`）。
5. 止损只向有利方向移动：入场棒收盘前不收紧（`R-EXE-002`）；尖峰阶段可以收紧，进入通道后等趋势测试入场价并恢复后才移保本（`C-006`）。
6. 持仓复核：假设空仓，此刻会不会按同样止损开同样的仓，不会就离场（`KU-EXT-RG-017`）。
7. 止损改远标 `STOP_WIDENED`（`R-EXE-003`），价格越过计划止损仍持仓标 `STOP_DELAYED`（`R-EXE-004`）。
8. 部分了结（`TAKE_PARTIAL`）可以用；不加仓。
9. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
10. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-RISK-001` | 风险 | 止损不大于利润目标 | 禁止多空 |
| `R-RISK-004` | 风险 | 交易者方程不为正：不交易 | 禁止多空 |
| `R-EXE-001` | 执行 | 没有离场理由就提前卖出时提醒 | 纪律标记 `EARLY_EXIT` |
| `R-EXE-002` | 执行 | 入场棒收盘前收紧止损时提醒 | 纪律标记 `EARLY_EXIT` |
| `R-EXE-003` | 执行 | 入场后把止损改远时提醒 | 纪律标记 `STOP_WIDENED` |
| `R-EXE-004` | 执行 | 价格越过计划止损仍持仓时提醒 | 纪律标记 `STOP_DELAYED` |
| `R-EXE-005` | 执行 | 逆势持仓遇到顺原趋势的第二次入场信号时离场 | 离场 |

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
| `R-RISK-001` | 6 | BOUNDARY 1、CONFLICT 1、COUNTER 1、EXTREME 1、MISSING 1、NORMAL 1 |
| `R-RISK-004` | 11 | BOUNDARY 2、CONFLICT 3、COUNTER 2、EXTREME 1、MISSING 1、NORMAL 2 |
| `R-EXE-001` | 3 | COUNTER 2、NORMAL 1 |
| `R-EXE-002` | 2 | COUNTER 1、NORMAL 1 |
| `R-EXE-003` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |
| `R-EXE-004` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |
| `R-EXE-005` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |

## Failure Modes

- 把逆势单的早走标成 `EARLY_EXIT`（`C-007`）。
- 用 1 分钟图收紧 5 分钟架构的止损（`KU-EXT-RV-002`）。
- 盈利单在第一次回撤时离场。
- 建议加仓或摊低成本。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
