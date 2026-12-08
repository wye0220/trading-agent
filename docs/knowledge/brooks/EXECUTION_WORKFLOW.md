# 执行流程

三本书蒸馏完成后的版本。每一步列出调用的 Skill 和规则；规则全部 `UNVALIDATED`，只用于人工轨的解释、提醒和纸面研究。

## 一、盘前

1. 确认数据可用：前一交易日的 RTH 完整、来源未降级。否则当日只做观察（`DATA_ERROR` → WAIT）。
2. 读背景：前一日高低收、隔夜高低点、15／60 分钟方向（由 Python 给出，只作说明，`C-001`）。
3. 确认当日风险状态：账户限额是否批准、日损上限、最多尝试次数；上月人工轨是否净亏损（决定 `R-RISK-006` 是否生效）。

## 二、每根 5 分钟 K 线收线后

1. **风险层**（`discipline-guard`）：`R-RISK-001`、`R-RISK-002`、`R-RISK-003`、`R-RISK-004`、`R-RISK-005`、`R-RISK-006`。命中禁止 → `NO_TRADE`，停止。
2. **环境**（`market-context`）：报告禁入（`R-CTX-003`）、紧凑交易区间（`R-CTX-016`）、中段且区间中部（`R-CTX-017`）。命中 → 停止。
3. **总在场内方向**（`always-in`）：`R-CTX-006`–`R-CTX-009`、`R-CTX-014`／`R-CTX-015`。禁止反向。
4. **形态**：顺势回撤（`trend-pullback`，`S-001`–`S-004`、`S-006`、`S-007`）、突破（`breakout-and-failure`，`S-005`）、区间（`trading-range`）、反转（`reversal`）。列出已满足和缺少的条件。
5. **触发**：信号 K 已收线、用止损单入场；反转信号只取自 5 分钟图（`R-TRG-003`）；强趋势中逆势只做二次入场（`R-TRG-004`／`R-TRG-005`）。没有触发 → WAIT。
6. **执行**：入场价、止损、目标的计算方法；手数由 Python 给出。1 分钟图只能细化已成立架构的入场时机（`C-010`）。
7. 输出：结论、引用的条目 ID、失效条件、缺失的输入。

## 三、持仓中（`trade-management`、`discipline-guard`）

1. 先确定持仓类型：顺势波段单还是逆势刮头皮单（入场前已定，入场后不改目标）。
2. 逆势单遇到顺原趋势的第二次入场信号 → 离场（`R-EXE-005`）。
3. 顺势单无理由离场 → `EARLY_EXIT`（`R-EXE-001`）；入场棒收盘前收紧止损 → `EARLY_EXIT`（`R-EXE-002`）。逆势单的早走不算（`C-007`）。
4. 止损改远 → `STOP_WIDENED`（`R-EXE-003`，watch 对应 `STOP_MOVED_AWAY`）；价格越过计划止损仍持仓 → `STOP_DELAYED`（`R-EXE-004`）；没有保护止损单 → watch 的 `NAKED_POSITION`。
5. 持仓复核：假设空仓，此刻会不会按同样止损开同样的仓；不会就离场（`MM-011`）。
6. 加仓 → watch 的 `COUNTERTREND_ADD`；人工轨不采用加仓（`C-003`）。

## 四、离场之后

1. 记录离场原因（止损、目标、强平、反向信号、人为提前）。
2. 同向再入场须有新的二次入场架构，且只再试一次（`R-RISK-005`）；否则 `RETRY_WITHOUT_NEW_SETUP`，watch 对应 `REENTRY_IN_COOLDOWN`。
3. 当日止损次数和日损的停手，按账户设置（`C-020`）。

## 五、盘后

1. 复盘只登记观察（发生了什么、当时知道什么、事后才知道什么），不改规则。
2. 亏损分成“按规则亏损”和“偏离规则”（`MM-012`）；只有偏离规则的才算纪律问题。
3. 观察积累到足够多的交易日后，才可以提出修改假设，走独立验证；单个失败案例不能作为修改依据。

## 与项目的对应

| 本流程 | 项目里的位置 |
| --- | --- |
| 风险层 | `risk_status`、`config/risk.yaml`、`config/accounts.yaml` |
| 纪律标记 | `docs/glossary.md` 的纪律事件和 watch 规则；对应表见 `SKILLS/discipline-guard/SKILL.md` |
| 输出 | `PretradeCheck`、`ScanExplanation`、`SessionReview` 的 `knowledge_refs` |
| 复盘与修改 | 阶段 6A 日复盘、阶段 6B 聚合、阶段 8 独立评测 |
