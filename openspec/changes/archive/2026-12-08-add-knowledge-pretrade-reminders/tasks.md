## 1. 配置

- [x] 1.1 `config/manual.yaml` 增加 `knowledge` 段：`enabled`、`rules`（`R-RISK-005`、`R-RISK-006`、`R-CTX-014`–`R-CTX-017`）、`tight_range`（`bars: 10`，basis `PARAMETER_TO_TEST`；`adr_fraction: 0.25`，basis `AUTHOR_STATED`，出处 `KU-NTC-RG-006`）；`manual/config.py` 解析并校验（规则 ID 格式、不重复；是否存在于知识库在预检时核对，不存在记 `UNAVAILABLE`，以免知识库损坏拖垮配置加载；缺省 `enabled: false`）

## 2. 输入计算

- [x] 2.1 新建 `src/trading_agent/knowledge/inputs.py`：K 线类输入（`bars_below_ema_last10`、`bars_above_ema_last10`、`time_et_minutes`、`position_in_day_range`、`in_tight_trading_range`），按 design 第 4、5 条取数，陈旧或不足时为 `None`
- [x] 2.2 账本类输入：`stops_same_direction_today`（同账户、交易日、品种根、仓位方向，`exit_kind='STOP'`，未隔离，`executed_at_utc <= t`）；`new_second_entry_setup` 由策略一致性结果推出；`prev_month_net_r` 恒为 `None`
- [x] 2.3 单元测试（合成 K 线）：可见性（未收线、晚到 revision）、陈旧、EMA 未就绪、等于 EMA 不计、盘前、区间中部、紧凑区间真／假／不足 N 根、止损计数只算同方向同品种、股票类品种全缺失

## 3. 预检接入

- [x] 3.1 `precheck()` 增加知识库部分：加载知识库、取登记规则交给 `decide()`、逐条状态、按计划方向生成提醒、写 `pre["knowledge"]` 和 `check["knowledge_refs"]`；失败记 `UNAVAILABLE` 不中断
- [x] 3.2 CLI 计划输出增加“知识库提醒（UNVALIDATED，只提醒）”几行；`--json` 原样带 `knowledge`
- [x] 3.3 预检测试：命中且同向出提醒、命中但方向无关不出提醒、结论／`discipline_flags`／风险预留不变、`knowledge_refs` 版本与 ID 合法且通过 `PretradeCheck` schema、知识库加载失败照常登记、`enabled: false` 时不写 `knowledge`、QQQ 全部 `INSUFFICIENT_INPUT`

## 4. 文档与验证

- [x] 4.1 更新 `docs/scan-plan-watch.md` 预检一节（知识库提醒、输入定义、紧凑区间的待测参数）、`src/trading_agent/knowledge/infer.py` 文档串、`docs/knowledge/brooks/SKILLS/discipline-guard/SKILL.md` 的输入说明；在 `docs/scan-plan-watch.md` 的“假设”节记下 design 第 5、6 条
- [x] 4.2 `knowledge validate --check-sources` 和完整 `uv run pytest` 通过
- [x] 4.3 合并后在主目录用一份 ES 草稿计划（不激活）实际跑一次预检，核对提醒和 `knowledge_refs`，再取消该计划

## Workflow follow-up

- 全部任务完成并合并后归档本 change。
