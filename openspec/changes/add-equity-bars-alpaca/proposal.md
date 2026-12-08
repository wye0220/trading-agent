# Proposal

## Why

你实际在 Alpaca 模拟盘交易 QQQ，但运行库里没有 SPY、QQQ 的 K 线，所以上一个变更接入的知识库提醒对它们全部是"输入不足"。"下跌中反复抄底"（`R-CTX-014`）、紧凑区间（`R-CTX-016`）、午间区间中部（`R-CTX-017`）这几条提醒，恰好在你真正下单的品种上用不上。

## What Changes

- 新增 SPY、QQQ 的 5 分钟线只读采集，来源 Alpaca 行情接口的 IEX 实时数据，记为来源 `alpaca_iex`（用户决定，2026-12-08）：
  - 只取 RTH（09:30–16:00 ET）、已收线的 K 线；
  - 可用时点记真实取数时刻；
  - 写成数据合同 CSV 后，走现有导入流程。
- 挂在现有盘中定时任务（`run-intraday.sh`，每 5 分钟）上，在节拍之前取数（用户决定）。
- `config/live_data.yaml` 放行 SPY、QQQ，首日 2026-11-24，与 ES、NQ 相同（用户决定）。首次运行回补到这一天，这样合并后马上就有 ADR10。这些日子与 ES、NQ 的放行日一样，只供人工轨使用，不进研究、基线、聚合和评测。
- 导入流程接受股票类品种的 K 线：
  - 合约标识就是代码；
  - 交易日状态由一个股票专用的小模块计算；
  - 不生成 1 小时派生线和参考价位。
- 知识库输入对股票类品种也计算 K 线类输入，K 线有就算、没有就缺失。`new_second_entry_setup` 仍为缺失（股票没有正式策略），所以 `R-RISK-005` 对它们仍是"输入不足"。
- Alpaca 网络访问多一个只读主机 `data.alpaca.markets`。仍然只发 GET，不含任何交易类请求。
- IEX 的个别成交价可能不是整分（如中间价成交），K 线价格按最近的 0.01 取整并计数报告。这沿用了 Alpaca 成交导入已有的做法。
- 不改表结构和 schema。不改基线代码摘要覆盖的文件（`contracts.py`、`days.py`、`context.py`、`config.py`、`sessions.py`、`bars.py`、`derive.py`、`strategies/`、`engine/`），所以受保护摘要清单不需要重签。也不碰冻结的评测和发布代码。

## Capabilities

### New Capabilities
- `equity-bar-collection`：股票类品种 5 分钟线的只读采集，包括来源、时段、已收线判断、可用时点、回补、取整、失败处理和调度。

### Modified Capabilities
- `alpaca-readonly`："只读"要求放宽到两个读取主机（模拟盘账户、行情数据），仍只发 GET、只有一处网络请求。
- `equity-instruments`：股票类品种可以有 K 线进运行库（只 RTH、只在实时放行窗口内）。仍没有策略 scope、回放和基线。
- `knowledge-rule-inputs`：K 线类输入对股票类品种也计算，合约标识用代码本身。
- `manual-plan-precheck`："知识库提醒"中"股票类品种全部输入不足"改为"按输入实际是否可得"。

## Impact

- 新代码：
  - `src/trading_agent/sources/alpaca_bars.py`：IEX K 线的请求与解析；
  - `src/trading_agent/equity_bars.py`：采集、写 CSV、导入；
  - `src/trading_agent/equity_days.py`：股票的交易日状态。
- 修改：
  - `sources/alpaca_rest.py`：主机白名单；
  - `sources/csv_source.py`：股票合约标识；
  - `pipeline.py`：股票的键绕开期货的派生线和日状态，改走 `equity_days`；
  - `knowledge/inputs.py`：股票也算 K 线类输入，用股票感知的合约解析；
  - `cli.py`：`collect --from-alpaca`；
  - `ops/launchd/run-intraday.sh`；
  - `config/live_data.yaml`。
  - `config/paths.yaml` 的 `source_priority` 不改：股票只有这一个来源，选来源时自然选中它；期货的来源选择不受影响。
- 文档：`docs/data-contract.md`、`docs/scan-plan-watch.md` 第八节、`docs/ops-runbook.md`。
- 运行：定时任务每 5 分钟多一次对 Alpaca 行情接口的 GET（两只代码，一次请求）。首次运行回补约 10 个交易日。
- 依赖 Alpaca 凭证。与现有 watch 用同一份凭证，凭证不打印、不写日志。
