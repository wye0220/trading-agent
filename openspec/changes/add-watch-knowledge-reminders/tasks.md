## 1. 共用求值

- [ ] 1.1 把 `manual/plans.py` 的 `knowledge_part` 中“载入 → 求值 → 逐条状态 → 提醒和引用”抽成预检和 watch 共用的函数；`knowledge_part` 调用它，返回结构不变
- [ ] 1.2 知识库按 `kb_version` 缓存载入，watch 每轮不重复读文件
- [ ] 1.3 既有预检测试（`test_knowledge_pretrade.py`、`test_plans.py`、`test_equity_manual.py`）原样通过

## 2. watch

- [ ] 2.1 `manual/config.py`：`knowledge.watch`（默认 true）；`LEVELS` 加 `KNOWLEDGE_REMINDER: INFO`；`RULES` 不加
- [ ] 2.2 `watch_state` 记挂单集合（`orders`）；第一轮只记录不提醒
- [ ] 2.3 识别三种触发（新开仓、加仓、新入场挂单），排除平仓方向和保护止损单
- [ ] 2.4 ES／NQ 用策略视图得到 alignment 和标签；股票缺失
- [ ] 2.5 命中且禁止该方向时写 `KNOWLEDGE_REMINDER`：`position_key` 含知识库规则 ID，`detail_json` 含 `kb_version`、`trigger`、`inputs`、`thresholds`、`knowledge_refs`；不参与解除
- [ ] 2.6 求值异常或关闭时记入 `unknown` 或跳过，不影响其他规则
- [ ] 2.7 `watch --once` 的中文输出能显示这类提醒（沿用现有提醒行）

## 3. 复盘与指标

- [ ] 3.1 `review/facts.py` 把 `KNOWLEDGE_REMINDER` 分到 `knowledge_reminders`，`alerts` 不含它
- [ ] 3.2 `review/build.py` 的人工轨加 `knowledge_reminders`；`render.py` 加一节
- [ ] 3.3 核对 `discipline.session_kpis` 和封存 `NO_ACTIVITY` 不受影响

## 4. 测试

- [ ] 4.1 新增 `tests/test_watch_knowledge.py`：挂限价买单触发 R-CTX-014；成交后不重复；保护止损单不触发；方向无关不提醒；第一轮隔夜挂单不提醒；加仓触发；ES 的 R-RISK-005 用策略视图；股票 R-RISK-005 输入不足；知识库损坏时 NAKED_POSITION 照常；`knowledge.watch: false` 不求值；行情过期不提醒；复盘单列且不产生 WATCH_ALERT_* 观察；指标不计入
- [ ] 4.2 既有 watch、复盘、封存测试原样通过；完整 `uv run pytest` 通过

## 5. 文档、验证与上线

- [ ] 5.1 文档：`docs/scan-plan-watch.md`（watch 规则表、知识库提醒一节、配置行、假设）、`docs/glossary.md`（纪律提醒一条）
- [ ] 5.2 `knowledge validate --check-sources`、`openspec validate`、完整 pytest 通过；基线代码摘要文件没有改动，`evaluate --digests` 仍 `MATCH`
- [ ] 5.3 合并后：用 `watch --once` 在主目录实测一轮（盘中），确认没有误报；有真实挂单或开仓时核对提醒和 Telegram 推送

## Workflow follow-up

- 全部任务完成并合并后归档本 change。
