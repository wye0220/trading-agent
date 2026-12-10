# Proposal

## Why

知识库提醒现在只在你登记计划（`plan ...`）时起作用。你不登记计划、直接在 Alpaca 下单时，知识库完全不参与，而“下跌中反复抄底”恰恰常发生在没登记计划、临时挂个限价买单的时候。盘中常驻的 `watch` 每轮都读你的持仓和挂单，是让知识库“主动”提醒的合适位置。

## What Changes

- `watch` 在三种情况下对照知识库规则求值（用户决定，2026-12-09）：
  - 新出现的持仓（新开仓）；
  - 持仓数量增加（加仓）；
  - 新出现的入场挂单：与现有持仓同向、或该品种没有持仓的挂单。平仓方向的挂单（含保护止损单）不算。
- 用与计划预检相同的规则（`config/manual.yaml` 的 `knowledge.rules`）、相同的输入定义和相同的“只对禁止该方向的命中提醒”口径。方向取持仓方向或挂单方向。
- 命中时发一条新的 watch 提醒 `KNOWLEDGE_REMINDER`，级别 `INFO`，和现有纪律提醒一样推送到 Telegram（用户决定）。文字写明规则 ID、规则名、实际输入值和阈值，并标明 `UNVALIDATED`、只提醒。提醒详情里带 `knowledge_refs`（`kb_version`、规则 ID 和它引用的知识单元 ID）。
- 去重：同一账户、品种、方向、知识库规则在静默窗口（现为 15 分钟）内只提醒一次，所以挂单后紧接着成交不会再提醒一次。
- 不算进纪律统计（用户决定）：`KNOWLEDGE_REMINDER` 不进每日指标的“每类提醒次数／处理时长／未解除比例”，不生成 `WATCH_ALERT_UNRESOLVED`、`WATCH_ALERT_REPEATED` 观察，也不让一个没有成交的交易日变成“有活动”。人工轨复盘里另列一节“知识库提醒”。
- 开关：`config/manual.yaml` 的 `knowledge` 段加 `watch: true`；改成 `false` 即 watch 不做知识库求值。`knowledge.enabled: false` 时同样不做。
- 知识库坏了、输入算不出时不影响 watch 其他规则：本轮只记“无法评估”。
- 不改表结构和 schema（`discipline_alerts.rule` 没有枚举约束，详情放 `detail_json`）；不改基线代码摘要覆盖的文件，也不碰冻结的评测和发布代码。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities
- `broker-watch`：新增“知识库提醒”要求（触发时机、方向、去重、级别、推送、不改变其他规则）。
- `knowledge-rule-inputs`：“只用于人工轨提醒”从“只在计划预检里使用”放宽到“计划预检和 watch”，仍不进策略、引擎、研究、基线、聚合和评测。
- `discipline-tracking`：“提醒与纪律的每日指标”写明不含 `KNOWLEDGE_REMINDER`。
- `daily-review`：人工轨复盘单列当天的知识库提醒，不把它们当成待处理的纪律提醒回顾。

## Impact

- 代码：`src/trading_agent/manual/watch.py`（新的一段求值）、`src/trading_agent/manual/plans.py`（把知识库求值抽成预检和 watch 共用的函数，预检行为不变）、`src/trading_agent/manual/config.py`（`knowledge.watch`、规则名）、`src/trading_agent/review/facts.py`／`build.py`／`render.py`／`rules.py`（单列）、`src/trading_agent/manual/discipline.py`（核对指标不含它）。
- 配置：`config/manual.yaml`。
- 文档：`docs/scan-plan-watch.md`（watch 规则表、知识库提醒一节、假设）、`docs/glossary.md`（纪律提醒一条）。
- 测试：新增 `tests/test_watch_knowledge.py`，既有 watch、预检、复盘测试必须不变通过。
- 运行：watch 由定时任务每天 09:25 启动，合并后第二天自动生效，不用重装。
