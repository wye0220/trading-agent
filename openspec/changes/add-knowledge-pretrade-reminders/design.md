## Context

- 计划预检在 `src/trading_agent/manual/plans.py` 的 `precheck()`，三部分：策略一致性（读常驻纸面运行的策略状态）、无新形态重试、账户风险；结果整体存进 `manual_plans.pretrade_json`，其中 `check` 必须符合 `PretradeCheck` schema（顶层 `additionalProperties: false`，`knowledge_refs` 已是可选字段）。
- 知识库推理器 `src/trading_agent/knowledge/infer.py` 的 `decide()` 原本只用于校验规则表和测试用例；它是纯函数，输入一个特征字典，返回命中、缺失和结论。
- 行情：运行库里 ES、NQ 有 tvfeed／webull 的 5 分钟线（`config/live_data.yaml` 放行的实时来源）；SPY、QQQ 没有。当日来源由 `context.day_row` 决定，可见 K 线用 `context.visible_bars`，ADR 用 `context.rth_day_ranges_asof`，EMA 用 `features.ema_series`。
- 人工成交 `manual_trades` 有 `exit_kind`、`side`（仓位方向）、`trading_day`，没有 R。
- 用户决定（2026-12-08）：命中只提醒，不改结论；先只做 ES／NQ。

## Goals / Non-Goals

**Goals:**
- 输入计算是一个无副作用、只读的模块，给定 `(con, settings, account_id, plan, now_utc, strategy view)` 返回特征字典，缺失一律为 `None`。
- 预检里只对登记的规则子集求值，逐条给出状态；提醒和引用可复现（同一输入同一结果）。

**Non-Goals:**
- 不给 watch、scan、复盘接知识库（以后另开）。
- 不实现 `countertrend_long`／`countertrend_short`、`reversal_plan`、`prev_month_net_r` 等其他输入。
- 不为股票类品种采集行情。
- 不改规则表、阈值和知识库的语义版本（`discipline-guard` 的 SKILL.md 补一段说明，知识库内容摘要随之变化，`kb_version` 的摘要后缀会变）。

## Decisions

1. **只对登记子集求值，不用 `decide()` 的总结论。** 知识库里大部分 `CONTEXT` 规则的输入本次都不计算，若对全表求值，`decide()` 会因背景层缺输入一律给 `INSUFFICIENT_INPUT`，没有信息量。做法：从配置 `knowledge.rules` 取规则 ID 列表，把这些规则交给 `decide()`，只用它的 `fired` 和 `insufficient`，不用 `decision`。备选是改 `decide()` 加过滤参数——不改，保持推理器只服务于校验。
2. **提醒只针对禁止计划方向的规则。** `FORBID_ALL` 总是相关；`FORBID_LONG` 只在计划做多时相关，`FORBID_SHORT` 镜像。命中但方向无关的照样记 `FIRED`，便于复盘看到当时背景。
3. **结果放在 `pretrade_json` 的 `knowledge` 键，`check` 里只加 `knowledge_refs`。** 不改 `PretradeCheck` schema 和表结构。`knowledge` 的形状：`{"status": "OK"|"UNAVAILABLE", "kb_version", "rules": [{"id","status","missing":[...]}], "inputs": {...}, "reminders": [{"rule_id","name","inputs","thresholds","text"}], "error"?}`。
4. **K 线的取法与扫描一致。** 当日来源取 `context.day_row(...).source`（盘前还没有 RTH K 线、日状态没有来源时，按同一来源优先级从当日此刻已可见的 5 分钟线里选，否则盘前的均线计数会无谓缺失）；实际合约按 `contracts.active_contract`；可见 K 线取当日实际合约最近 120 根（含 ETH，与 `features.build_context` 的 EMA 口径一致），足够 EMA20 预热和最近 10 根计数。陈旧判断复用 `manual.strategy_state_max_age_bars`。
5. **紧凑区间的量化定义**：最近 N 根已收线 RTH K 线的高度 ≤ k × ADR10。k = 0.25，依据 `KU-NTC-RG-006` 的“约日均区间 1/4–1/5”，取较宽的 1/4，配置里标 `AUTHOR_STATED`；N = 10，配置里标 `PARAMETER_TO_TEST`。只看高度，不看重叠度和十字星比例——重叠度原书没有给数，加进来就要多一个无依据参数。
6. **`new_second_entry_setup` 复用策略一致性的结果。** 预检已经调用 `evaluate_pretrade_alignment`；当它返回 `ALIGNED` 且证据里的 `label` 是 H2／L2 时为真，策略状态可用但不满足时为假，`view is None` 或股票类品种时为 `None`。不新开一次策略求值。
7. **知识库失败不拖垮预检。** 加载（`load_default`）或求值抛错时记 `UNAVAILABLE` 和错误信息，预检继续。规则表本身的正确性仍由 `knowledge validate` 和测试保证。
8. **knowledge_refs 的内容**：有提醒的规则 ID + 各自 `units` 字段的知识单元，去重、保序，截到 20 个；`kb_version` 取加载结果的版本串。没有提醒时不写该字段（schema 要求 `ids` 至少 1 个）。

## Risks / Trade-offs

- [规则 `UNVALIDATED`，提醒可能误导] → 每条提醒写明 `UNVALIDATED`，不改结论，不进任何统计；CLI 输出同样标注。
- [紧凑区间定义过简，误报或漏报] → N 标 `PARAMETER_TO_TEST`，可在配置里调；规格和提醒里写明是本项目定义。
- [开盘前 30 分钟 `in_tight_trading_range`、`position_in_day_range` 常缺失] → 明确为 `INSUFFICIENT_INPUT`，不推断。
- [实时行情只在登记首日之后进运行库] → 早于登记日的预检（只会出现在测试和回放里）取不到 K 线，按缺失处理；研究和评测不调用本模块。
- [`infer.py` 的文档说它只用于校验] → 更新文档：本次起也被人工轨预检调用，仍只读特征、不产生订单意图。

## Migration Plan

- 无表结构和 schema 变更，不需要 migration。旧计划的 `pretrade_json` 没有 `knowledge` 键，读取方按“未计算”处理。
- 配置 `config/manual.yaml` 新增 `knowledge` 段，缺省时开关为关（`enabled: false` 的语义：不计算、不写 `knowledge` 键），本次合并时设为开。
- 回退：把 `knowledge.enabled` 设为 `false` 即可，不需要改代码。
