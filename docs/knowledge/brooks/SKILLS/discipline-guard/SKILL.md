# discipline-guard

## Skill Name

`discipline-guard`

## Description

针对三个纪律问题的提醒：下跌中反复抄底、盈利单过早卖出、拖延或扩大止损。把规则命中结果和 watch 规则映射到项目已有的纪律事件名。

标记名与 `docs/glossary.md` 的纪律事件和 watch 规则一致。下表是规则命中、纪律事件和 watch 规则的对应：

| 用户的问题 | 纪律事件 | 规则或依据 | watch 规则 |
| --- | --- | --- | --- |
| 下跌中反复抄底 | `COUNTERTREND_BEFORE_CONFIRMATION` | 计划方向被背景层或形态层的逆势禁止否决：`R-CTX-001`／`R-CTX-002`、`R-CTX-004`／`R-CTX-005`、`R-CTX-006`／`R-CTX-007`、`R-CTX-014`／`R-CTX-015`、`R-SET-001`／`R-SET-002`、`R-TRG-004`／`R-TRG-005` | — |
| 下跌中反复抄底 | `RETRY_WITHOUT_NEW_SETUP` | `R-RISK-005` 命中（同向止损后没有新的二次入场架构，或已再试过一次） | `REENTRY_IN_COOLDOWN`（watch 的证据里列出有没有新 setup） |
| 下跌中反复抄底 | `COUNTERTREND_ADD` | 没有对应规则（按用户决定不加仓）；引用 `KU-RSK-RG-019` | `COUNTERTREND_ADD` |
| 盈利单过早卖出 | `EARLY_EXIT` | `R-EXE-001` v2（顺势单无理由离场）、`R-EXE-002`（入场棒收盘前收紧止损）；逆势单的早走不算（`C-007`） | — |
| 延迟止损、扩大止损 | `STOP_WIDENED` | `R-EXE-003` | `STOP_MOVED_AWAY` |
| 延迟止损、扩大止损 | `STOP_DELAYED` | `R-EXE-004` | — |
| 延迟止损、扩大止损 | `NAKED_POSITION` | 没有对应规则；引用 `KU-RSK-RG-014`、`KU-RSK-RV-012` | `NAKED_POSITION` |
| 计划纪律 | `UNPLANNED` | 没有对应规则；引用 `KU-POS-RG-002`、`KU-PSY-TR-012` | `UNPLANNED_ENTRY` |
| 计划纪律 | `MISSING_EVIDENCE` | 计划缺少可观察证据或第二个理由（`KU-ENT-RG-027`，`C-021`） | — |
| 当日风险 | — | 账户日损上限由用户配置（`C-020`）；引用 `KU-PSY-TR-017`、`KU-PSY-RV-022` | `DAILY_LOSS_NEAR_LIMIT` |

计划预检的额外提醒（不改结论，只提醒）：登记逆势限价入场 → `DEVIATES`（`C-009`）；没有第二个理由或没有挂目标单 → 提醒（`C-021`）。

## Activation Conditions

人工计划预检、watch 提醒和复盘时。

## Required Inputs

由 Python 在决策时点计算，只含已收线、已可见的数据；缺哪一项就写进 `insufficient_inputs`，涉及风险层或背景层的规则缺输入时结论是 `INSUFFICIENT_INPUT`。

- `stops_same_direction_today`
- `new_second_entry_setup`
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

已由人工轨计划预检计算的（2026-12-08，定义见 `docs/scan-plan-watch.md`「知识库提醒」）：`stops_same_direction_today`、`new_second_entry_setup`。预检只对登记的规则子集求值、只提醒，不用总结论；其余输入尚未计算。

## Knowledge Dependencies

- 知识单元：`KU-PSY-RV-016`、`KU-RSK-RG-019`、`KU-RSK-RG-014`、`KU-RSK-RG-007`、`KU-RSK-RV-012`、`KU-PSY-RV-020`、`KU-EXT-RG-016`、`KU-ENT-RG-029`、`KU-ENT-RG-027`
- 思维模型：`MM-009`、`MM-010`、`MM-011`、`MM-012`
- 冲突：`C-003`、`C-004`、`C-007`、`C-009`、`C-013`、`C-020`、`C-021`（`UNRESOLVED` 的冲突两边都要列出，结论不强于较保守的一方）

## Execution Steps

1. 检查必需输入是否齐全，不齐全就停在这一步，列出 `insufficient_inputs`。
2. 读计划和账户快照，确认计划的方向是否逆着总在场内方向（交给 `always-in`、`reversal`）。
3. 逆势计划被背景层或形态层禁止时，标 `COUNTERTREND_BEFORE_CONFIRMATION`。
4. 查当天同品种同方向的止损次数和是否登记了新的二次入场架构（`R-RISK-005`），不满足标 `RETRY_WITHOUT_NEW_SETUP`。
5. 持仓中逐根检查：止损是否改远（`R-EXE-003`）、价格是否越过计划止损（`R-EXE-004`）、顺势单是否无理由离场或过早收紧（`R-EXE-001`、`R-EXE-002`）。
6. 把 watch 已经报出的规则（`NAKED_POSITION`、`STOP_MOVED_AWAY`、`REENTRY_IN_COOLDOWN`、`UNPLANNED_ENTRY`、`COUNTERTREND_ADD`、`DAILY_LOSS_NEAR_LIMIT`）原样并入 `flags`，并附知识库依据。
7. 复盘时把亏损分成“按规则亏损”和“偏离规则”（`MM-012`）；只有偏离规则的才输出纪律标记。
8. 对每条规则写出命中或未命中的可观察证据（`observable_evidence`），引用的 ID 写进 `knowledge_refs`。
9. 输出结论和失效条件；`validation_status` 一律 `UNVALIDATED`。

## Decision Rules

按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，高层的禁止压过低层的入场。

| 规则 | 层级 | 名称 | 动作 |
| --- | --- | --- | --- |
| `R-RISK-005` | 风险 | 止损后再入场须有新的二次入场架构，且只再试一次 | 禁止多空 |
| `R-EXE-001` | 执行 | 没有离场理由就提前卖出时提醒 | 纪律标记 `EARLY_EXIT` |
| `R-EXE-002` | 执行 | 入场棒收盘前收紧止损时提醒 | 纪律标记 `EARLY_EXIT` |
| `R-EXE-003` | 执行 | 入场后把止损改远时提醒 | 纪律标记 `STOP_WIDENED` |
| `R-EXE-004` | 执行 | 价格越过计划止损仍持仓时提醒 | 纪律标记 `STOP_DELAYED` |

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
| `R-RISK-005` | 6 | BOUNDARY 2、CONFLICT 1、COUNTER 1、MISSING 1、NORMAL 1 |
| `R-EXE-001` | 3 | COUNTER 2、NORMAL 1 |
| `R-EXE-002` | 2 | COUNTER 1、NORMAL 1 |
| `R-EXE-003` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |
| `R-EXE-004` | 3 | BOUNDARY 1、COUNTER 1、NORMAL 1 |

## Failure Modes

- 把逆势单的早走标成 `EARLY_EXIT`（`C-007`）。
- 因为单笔亏损就建议改规则（`MM-012`）。
- 建议加仓、宽止损或手数（用户决定不收录，`C-003`、`C-004`）。
- 自行设定连亏停手笔数（`C-020`，由用户在账户设置中决定）。
- 输入缺失时仍给出方向判断。
- 引用不存在的 ID（输出会被丢弃）。
- 用事后才知道的信息解释当时的判断。
