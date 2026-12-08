## Why

Brooks 知识库已经有防反复抄底、防中段乱做的规则（`R-CTX-014`–`R-CTX-017`、`R-RISK-005`），但人工轨的计划预检还没用上它们：这些规则需要的输入没有 Python 实现，预检输出里也没有 `knowledge_refs`。规则于是只停留在文档里，预检时不会提醒“近 10 根有 7 根在均线下方还想做多”“紧凑区间里下单”这类情况。

## What Changes

- 新增一组由 Python 计算的知识库规则输入，只用决策时点已收线、已可见的 5 分钟线和人工成交账本：
  - `bars_below_ema_last10`／`bars_above_ema_last10`（`R-CTX-014`／`R-CTX-015`）
  - `in_tight_trading_range`（`R-CTX-016`，量化定义是本项目提出的 `PARAMETER_TO_TEST`）
  - `time_et_minutes`、`position_in_day_range`（`R-CTX-017`）
  - `stops_same_direction_today`、`new_second_entry_setup`（`R-RISK-005`）
  - 计划本身的方向：`countertrend_long`／`countertrend_short` 不在本次范围，按缺失处理
- 计划预检调用知识库推理器 `decide()`，只对 ES、NQ（有 5 分钟线的期货品种）计算；SPY、QQQ 等股票类品种的知识库部分标“输入不足”。
- 规则命中**只提醒**：预检结论（`ALIGNED`／`DEVIATES`／`BLOCKED_BY_RISK`）、`discipline_flags`、风险预留都不变。提醒和命中规则写进预检结果的知识库部分，`PretradeCheck.knowledge_refs` 列出引用的 ID 和 `kb_version`。
- `R-RISK-006`（上月人工轨净亏损时不做反转）需要上月净 R，现有人工成交没有计划关联、算不出 R，本次不做，始终列为输入不足。
- 已有的纪律事件判定（`STOP_WIDENED`、`STOP_DELAYED`、`EARLY_EXIT`、`RETRY_WITHOUT_NEW_SETUP`、`COUNTERTREND_BEFORE_CONFIRMATION`）保持不变。
- 不改 SQLite 表结构、不改 `PretradeCheck` schema（`knowledge_refs` 已是可选字段）、不改引擎和策略、不改冻结的评测与发布代码。

## Capabilities

### New Capabilities
- `knowledge-rule-inputs`: 由 Python 从可见行情和人工账本计算知识库规则所需的输入，含各输入的定义、可见性约束和缺失规则。

### Modified Capabilities
- `manual-plan-precheck`: 预检新增“知识库提醒”部分：调用知识库规则、只提醒不改结论、输出 `knowledge_refs`。

## Impact

- 代码：新增 `src/trading_agent/knowledge/inputs.py`（输入计算）；`src/trading_agent/manual/plans.py` 的 `precheck()` 增加知识库部分；`cli.py` 的计划输出多显示几行提醒。
- 配置：`config/manual.yaml` 增加 `knowledge` 段（紧凑区间的待测参数、开关）。
- 数据：只读运行库里已有的 ES／NQ 5 分钟线（当日来源与扫描一致）和 `manual_trades`；不新增数据来源，不进研究切分和评测。
- 文档：`docs/scan-plan-watch.md` 的预检一节、`docs/knowledge/brooks/SKILLS/discipline-guard/SKILL.md` 的输入说明。
- 不影响：引擎、策略、扫描器、watch、评测、发布；运行中的定时任务只在下一次 `plan` 命令时用到新代码。
