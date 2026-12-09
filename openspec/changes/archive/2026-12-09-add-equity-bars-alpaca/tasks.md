## 1. 只读访问

- [x] 1.1 `sources/alpaca_rest.py`：一处 GET，主机白名单（`paper-api.alpaca.markets`、`data.alpaca.markets`），端点表加 `stock_bars`（`/v2/stocks/bars`）。支持额外查询参数和翻页，凭证不进错误信息
- [x] 1.2 `sources/alpaca_bars.py`：组请求参数（`symbols`、`timeframe=5Min`、`feed=iex`、`adjustment=raw`、`start`、`end`、`limit`），翻页设上限，把返回解析成 `{代码: [{start, open, high, low, close, volume}]}`；返回无法解析时报 `BAD_RESPONSE`
- [x] 1.3 测试：源码只有一处 urlopen，方法 GET，主机在白名单里，没有交易类端点；非白名单主机在发请求前被拒绝；用假传输层测翻页和解析

## 2. 采集

- [x] 2.1 `src/trading_agent/equity_bars.py`：
  - 读放行窗口，得到登记的股票类品种；
  - 回补起点取"最后一个交易日"与"放行首日"中较晚者；
  - 只保留 RTH 的已收线 K 线；
  - 价格按 0.01 取整并计数；
  - 按交易日写 CSV（`<data_root>/alpaca_iex/<代码>/<代码>/<日>.csv`，复用 `collect._existing`／`_append`）后调用 `run_ingest`；
  - 失败时不写数据，记去重告警 `EQUITY_BARS_FETCH_FAILED`。
- [x] 2.2 `cli.py`：`collect --from-alpaca`（文字输出和 `--json`）
- [x] 2.3 `config/live_data.yaml`：`sources` 加 `alpaca_iex`，`from_day` 加 SPY、QQQ 为 2026-11-24
- [x] 2.4 `ops/launchd/run-intraday.sh`：本地线之后加一步 `collect --from-alpaca`，失败只写日志
- [x] 2.5 测试（假传输层）：
  - 盘前盘后丢弃、未收线丢弃、未放行代码不请求；
  - 半分价取整及计数、重复采集不产生新行、内容变化写成新 revision；
  - 首次回补从放行首日开始、没有凭证时 `CREDENTIALS_MISSING` 且无新行。

## 3. 导入

- [x] 3.1 `sources/csv_source.py`：股票类品种的合约标识必须等于代码，不经过期货的规范化
- [x] 3.2 `pipeline.py`：把受影响的键按期货／股票分组，股票组不进 `derive.rebuild` 和 `days.refresh`
- [x] 3.3 新建 `src/trading_agent/equity_days.py`：股票的交易日状态（来源、应有根数、实有根数、缺口、完整、进行中），不写 `rth_days`、`reference_levels`，不生成 1 小时线
- [x] 3.4 核对其他按品种遍历的代码（`report.py`，以及 grep 到的 `FROM trading_days`、`settings.instruments` 遍历点）遇到股票行不出错，需要时跳过股票
- [x] 3.5 测试：
  - QQQ 完整一天的状态正确、没有 1 小时线；
  - 缺一根时记 `UNEXPECTED_GAP`；
  - 同一次导入混有 ES 和 QQQ 时，ES 的派生线和日状态与只导入 ES 逐行一致；
  - 基线代码摘要（`research.baseline.code_digest`）与 main 相同。

## 4. 知识库输入

- [x] 4.1 `knowledge/inputs.py`：合约解析改用股票感知的 `manual.common.active_contract`；`compute` 对股票也计算 K 线类输入；`new_second_entry_setup` 对股票仍为缺失
- [x] 4.2 测试：QQQ 有 K 线时四个 K 线类输入有值、`R-CTX-014` 命中并出提醒、`R-RISK-005` 输入不足；没有 K 线时全部输入不足；QQQ 盘前判为过期

## 5. 文档与验证

- [x] 5.1 文档：
  - `docs/data-contract.md`：来源 `alpaca_iex`、放行、只 RTH、可用时点、取整假设、IEX 不是全市场数据；
  - `docs/scan-plan-watch.md` 第八节：SPY、QQQ 现在有 K 线，知识库提醒可用；
  - `docs/ops-runbook.md`：盘中任务多一步，以及失败时怎么查；
  - `CLAUDE.md`：实时放行一句补上 SPY、QQQ 和 `alpaca_iex`。
- [x] 5.2 `knowledge validate --check-sources`、`openspec validate`、完整 `uv run pytest` 通过；`evaluate --digests` 在 worktree 里仍为 `MATCH`
- [x] 5.3 合并后在主目录：
  - 运行 `collect --from-alpaca` 完成回补，核对 SPY、QQQ 的交易日状态、取整计数和缺口；
  - 盘中再看一轮定时任务日志；
  - 用一份 QQQ 草稿计划实际预检（不激活），核对知识库输入和提醒，然后取消。
  - 结果（2026-12-08／12-09）：回补 1,488 根，20 个交易日全部完整、无异常；12-09 盘中 8 轮全部成功、0 失败，可用时点比收线晚 40–42 秒（整点那轮 132 秒）；QQQ 做多草稿 `plan_3f140dd6636e` 4 个 K 线类输入中 3 个有值（`in_tight_trading_range` 因当日 RTH 只有 7 根，少于 10 根，按规格缺失），R-CTX-015 触发但只禁做空、做多不提醒；做空镜像草稿 `plan_6e9f34f90855` 出 R-CTX-015 提醒，`knowledge_refs` 一致；两份都已取消。

## Workflow follow-up

- 全部任务完成并合并后归档本 change。
