## Context

- 人工轨的默认账户是 Alpaca 模拟盘，交易 SPY、QQQ。它们已经登记为股票类品种：换月规则种类 `none`，tick 0.01，`months: []`。运行库里还没有它们的 K 线，所以计划预检的知识库部分对它们全部是"输入不足"。
- Alpaca 现有的只读访问在 `sources/alpaca_rest.py`：一个 `RestTransport.get`，只连模拟盘主机，只发 GET。凭证依次读环境变量、`<data_root>/secrets/alpaca.env`、项目根的 `.env`。
- 盘中采集：`run-intraday.sh` 每 5 分钟由 launchd 触发，先执行 `collect --from-tvfeed`（期货本地线，写 CSV 后调 `run_ingest`），再按需执行 Webull，最后跑 `tick`。
- 导入流水线 `pipeline.run_ingest`：先导入文件，再执行 `derive.rebuild`（派生 1 小时线），然后执行 `days.refresh`（交易日状态和参考价位）。`derive.rebuild_day`、`days.refresh_day`、`context.reference_levels_asof` 都调用 `contracts.active_contract`。股票没有合约链，这个调用会抛 `ContractError`。
- `research/baseline.py` 的 `CODE_PATHS`（`strategies`、`engine`、`features.py`、`context.py`、`sessions.py`、`contracts.py`、`bars.py`、`derive.py`、`days.py`、`config.py`）构成基线代码摘要，也就是受保护清单里的 `engine_sha256`。改其中任何一个文件，都会让 `evaluate --digests` 显示 `DIGEST_MISMATCH`，需要用户重签。
- 用户决定（2026-12-08）：
  - 用 IEX 实时数据；
  - 只取 RTH；
  - 从 2026-11-24 起回补；
  - 挂在盘中定时任务上，每 5 分钟取一次。

## Goals / Non-Goals

**Goals:**
- 合并后 SPY、QQQ 每个交易日 RTH 有 5 分钟线进运行库，延迟不超过一轮定时任务。计划预检的 K 线类知识库输入对它们可以计算。
- 不触碰基线代码摘要覆盖的文件，不需要重签摘要清单。

**Non-Goals:**
- 不取盘前盘后的 K 线，不为股票定义 ETH 和交易日划分。
- 不给股票建策略 scope、扫描、回放、基线或参考价位，也不生成 1 小时线。
- 不改 watch 的规则（watch 以后可以用这些 K 线，另开变更）。
- 不订阅、不使用 SIP 全市场数据。

## Decisions

1. **一处网络请求，两台白名单主机。**
   - 把 `alpaca_rest.RestTransport.get` 改成"按主机加路径加参数发 GET"，白名单只有 `paper-api.alpaca.markets` 和 `data.alpaca.markets`。端点表加一项行情 K 线 `/v2/stocks/bars`。
   - 端点名以外的路径、白名单以外的主机，在发请求之前就拒绝。
   - 已有的源码检查测试（断言没有交易类调用、只有一处 urlopen）照旧有效，再加一条断言：K 线端点只连 `data.alpaca.markets`。
   - 备选是另写一个客户端。不采用，因为会多出一处网络代码。
2. **请求方式。**
   - 参数：`symbols=SPY,QQQ`、`timeframe=5Min`、`feed=iex`、`adjustment=raw`、`start`、`end`、`limit=10000`。按 `next_page_token` 翻页，页数设上限，防止死循环。
   - 回补起点：每只代码取"库里该代码最后一个交易日"与"放行首日"中较晚者。多只代码取最早的起点，合成一次请求。
   - 返回的 `t` 是 K 线起始时刻（RFC 3339），对齐到 300 秒。
3. **丢弃规则。**
   - 用 `sessions.classify`（只读调用，不改它）判断时段，不是 RTH 的丢弃。
   - `start + 300 > 取数时刻` 的视为未收线，丢弃。
   - 交易日不在放行窗口内的不写。
   - 这几类各自计数，写进采集结果。
4. **取整。**
   - IEX 有中间价成交，K 线价格可能是半分。数据合同对期货的规定是"不能被 tick 整除记 `OFF_TICK_PRICE`，不四舍五入"，但对股票照搬会丢掉整根 K 线，形成缺口。
   - 做法：采集时用 `Decimal.quantize(0.01, ROUND_HALF_UP)` 取整后写 CSV，结果里报告 `rounded_prices`。
   - 依据：Alpaca 成交导入已经按最近的 tick 取整（`alpaca-readonly` 规格）。取整只影响 IEX 来源，期货不变。
   - 写进 `docs/data-contract.md` 的假设节。
5. **CSV 与导入。**
   - 路径：`<data_root>/alpaca_iex/<代码>/<代码>/<交易日>.csv`，列与数据合同相同，`fetched_at_utc` 为取数时刻。
   - 复用 `collect._existing`／`_append`／`_norm` 去重：内容相同不写，变化写成新行，导入时成为新的 revision。
   - 写完调用 `run_ingest(kind="collect", write_report=False)`。
   - `csv_source` 遇到股票类品种时，合约标识必须等于代码，不经过期货的 `normalize`／`parse`。
6. **股票的派生线和日状态绕开期货代码。**
   - 在 `pipeline.run_ingest` 里，把 `touched` 和 `last_days` 按品种分成期货和股票两组。期货组原样交给 `derive.rebuild` 和 `days.refresh`。
   - 股票组交给新模块 `equity_days.refresh`：按 `trading_day` 用 `context.visible_bars`（只读调用）数 RTH 根数，写 `trading_days` 一行，口径与期货一致：
     - `contract_id` 是代码；
     - `roll_rule_version` 是 `none`；
     - 来源用 `days.pick_source`（只读调用）；
     - 有缺口时记 `UNEXPECTED_GAP`，当日未结束时记 `DAY_IN_PROGRESS`。
   - 不写 `rth_days`、`reference_levels`，也不生成 1 小时线。
   - 这样基线摘要覆盖的文件一个都不改。`report.py` 遍历品种的地方同样跳过股票（它在摘要之外，可以改）。
7. **放行窗口。**
   - `config/live_data.yaml`：`sources` 加 `alpaca_iex`，`from_day` 加 `SPY: 2026-11-24`、`QQQ: 2026-11-24`。
   - 股票没有切分登记，`live_window.effective` 的封存冲突检查自然通过。
   - 截止日之后的 K 线按放行窗口保留，`enforce_cutoff` 不会把它们移出。
8. **知识库输入。**
   - `knowledge/inputs.py`：合约解析改用 `manual.common.active_contract`（股票返回代码）；`compute` 对股票也调用 `bar_inputs`。`new_second_entry_setup` 仍按"股票为缺失"处理。
   - 预检侧（`plans.knowledge_part`）不用改：它把 `equity` 传给 `compute`，由 `compute` 决定哪些输入缺失。
9. **调度和失败。**
   - `run-intraday.sh` 在本地线之后、Webull 之前加一步 `collect --from-alpaca`。这一步失败只写日志，不影响后面的步骤。
   - 采集失败时，以 `EQUITY_BARS_FETCH_FAILED` 为去重键记一条 WARN 告警，静默窗口沿用告警配置。
   - 凭证缺失记 `CREDENTIALS_MISSING`：只告警一次，不重复刷屏，同样受去重约束。

## Risks / Trade-offs

- **IEX 不是全市场数据**：高低点和成交量与 SIP 略有差异，可能影响紧凑区间高度和日区间位置的边界判断。
  - 来源名明确写 `alpaca_iex`；
  - 文档写明这一点；
  - 提醒本来就标了 `UNVALIDATED`，只提醒。
- **IEX 某个 5 分钟没有成交**：会形成缺口，交易日标为不完整，这一天不参与 ADR。
  - SPY、QQQ 在 IEX 上几乎每分钟都有成交，风险低；
  - 实测后会在报告里写明缺口情况。
- **取整偏离数据合同的期货原则**：只适用于 IEX 来源，有计数，写入假设节。
- **Alpaca 免费账户的请求频率限制**：每 5 分钟一次请求，远低于限额。
- **`pipeline` 分组遗漏**：漏掉的股票键会进入期货代码并抛错，导致整次导入失败。
  - 加测试：同一次导入里混有 ES 和 QQQ，两边结果都正确；
  - ES 部分与只导入 ES 时逐行一致。
- **报告或其他按品种遍历的代码遇到股票行出错**：实施时 grep 全部 `FROM trading_days`、`settings.instruments` 的遍历点逐一核对，再跑完整 pytest 和一次真实的 `ingest`。

## Migration Plan

- 没有表结构变更。合并后由定时任务的第一次运行完成回补，也可以手动执行 `collect --from-alpaca`。
- 回退：从 `live_data.yaml` 去掉 SPY、QQQ 和 `alpaca_iex`，再从 `run-intraday.sh` 去掉那一行。已入库的 K 线留着不影响期货，需要时再按用户确认删除（破坏性操作，先问）。

## Open Questions

- 没有需要你决定的问题。实施时有两件事要实测并在报告里写明：
  - 真实返回里半分价出现的频率；
  - 有没有空缺的 5 分钟。
