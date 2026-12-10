# Design

## Context

- `watch`（`src/trading_agent/manual/watch.py`）每轮读一次 Alpaca 模拟盘的持仓、挂单和当日成交，评估 6 条纪律规则，写 `discipline_alerts` 和 `alerts`，后者由告警分发推到 Telegram（`config/ops.yaml` 的 `push_levels` 含 `INFO`）。
- 计划预检的知识库求值在 `manual/plans.py` 的 `knowledge_part`：载入知识库，用 `knowledge/inputs.compute` 算输入，`knowledge/infer.decide` 求值，只为禁止计划方向的命中生成提醒和 `knowledge_refs`。
- 复盘（`review/facts.py` → `build.py`／`rules.py`／`render.py`）读当天全部 `discipline_alerts`，统计每类次数、处理时长，并生成 `WATCH_ALERT_UNRESOLVED`／`WATCH_ALERT_REPEATED` 观察；`discipline.session_kpis` 只按 `RULES` 元组统计。

## Goals / Non-Goals

Goals：你不登记计划直接挂单或开仓时，也能收到知识库提醒；与预检完全同一口径。

Non-Goals：不改预检结论和 watch 现有 6 条规则的行为；不拦单、不下单；不把知识库提醒算进纪律指标；不做持仓期间的持续检查（用户没选）；不做出场类规则（`trade-management`）。

## Decisions

### D1 共用求值函数
把 `knowledge_part` 里“载入 → 求值 → 逐条状态 → 只为禁止该方向的命中生成提醒和引用”抽成 `knowledge/pretrade.py`（或 `manual/knowledge_eval.py`）里的 `evaluate(settings, con, *, account_id, root, side, now_utc, cfg, equity, strategy_available, alignment, label)`。`knowledge_part` 改成调用它，返回值结构不变，预检的既有测试原样通过。watch 调用同一个函数。

### D2 触发和方向
- 新开仓：上一轮该 `账户:合约:方向` 数量为 0；加仓：绝对数量变大。方向取持仓方向。
- 新入场挂单：`order_id` 不在上一轮记下的挂单集合里，并且 `BUY` 时该合约没有空仓、`SELL` 时没有多仓（否则是平仓或保护单）。方向 `BUY→LONG`、`SELL→SHORT`。挂单集合存 `watch_state` 的 `orders` 键。
- watch 刚启动的第一轮：已有的挂单和持仓不当成“新的”，只记下来（避免每天 09:25 把隔夜挂单全提醒一遍）。现有的 `positions` 状态跨天保留，开仓判断沿用现有逻辑。

### D3 策略相关输入
ES／NQ 有正式策略：用 `strategy_view` + `evaluate_pretrade_alignment`（与 `COUNTERTREND_ADD` 和预检相同）得到 `alignment` 和标签，喂给 `new_second_entry_setup`。挂单用挂单价，持仓用均价。策略状态不可用时该输入缺失。股票类品种：缺失（与预检相同）。

### D4 记录、去重、级别
- 规则名 `KNOWLEDGE_REMINDER`，`LEVELS` 里设为 `INFO`。`position_key` = `账户:合约:方向:知识库规则ID`，复用现有 `_alert` 的静默窗口去重。
- `detail_json`：`kb_version`、`kb_rule_id`、`trigger`（`OPEN`／`ADD`／`ENTRY_ORDER`）、`order_id`（挂单时）、`inputs`、`thresholds`、`knowledge_refs`。
- 不做“解除”：知识库提醒是一次性的事实陈述，`resolved_at_utc` 留空，也不因为持仓消失去解除（解除列表不含它）。

### D5 不进纪律统计
- `manual/config.RULES` 不加它（它不是可开关的纪律规则，开关在 `knowledge.watch`），所以 `session_kpis` 的提醒统计自然不含它。
- `review/facts.py` 把当天的 `discipline_alerts` 分成两份：`alerts`（不含 `KNOWLEDGE_REMINDER`，其后的处理全部不变）和 `knowledge_reminders`。`build.py` 在人工轨 `manual_track`（在 `detail` 里，不受 `SessionReview` schema 约束）加 `knowledge_reminders` 列表；`render.py` 加一节。`rules.py` 只看 `alerts`，所以不会生成 `WATCH_ALERT_*` 观察。
- 封存判断 `NO_ACTIVITY` 用 `session_kpis`，不含它：只有知识库提醒、没有成交的交易日仍是 `NO_ACTIVITY`（提醒仍在 `discipline_alerts` 和 Telegram 里）。

### D6 失败隔离
知识库求值整段包在 try 里：异常时在本轮输出的 `unknown` 里记 `{"rule": "KNOWLEDGE_REMINDER", "why": ...}`，其他规则照常。K 线过期时输入缺失、规则 `INSUFFICIENT_INPUT`，不提醒。

### D7 开关
`knowledge.watch`（默认 `true`）。缺 `knowledge` 段或 `enabled: false` 时同样不求值。

## Risks / Trade-offs

- 提醒数量：一天几笔交易就几条；同方向 15 分钟内只一条。若太吵，可以把 `knowledge.watch` 关掉或调静默窗口。
- 挂单后立即成交（同一轮里既没看到挂单、又出现了持仓）：按新开仓提醒，结果相同。
- 每轮多一次知识库载入和 K 线查询：只在有新开仓／加仓／新挂单的那一轮做，平时没有开销。知识库载入按 `kb_version` 缓存。
- 规则全部 `UNVALIDATED`：文字里写明“只提醒”，不进任何指标，不影响候选和评测。

## Migration Plan

无表结构变更。合并后 watch 第二天 09:25 启动时自动生效。回退：`knowledge.watch: false`。

## Open Questions

无（触发时机、推送级别、是否进纪律统计已由用户决定）。
