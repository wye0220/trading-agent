# Proposal

## Why

进化链现在提不出新假设：候选只来自 `config/evolve.yaml` 的 3 个手写模板，回放结果也不会引出下一轮提案。最近一次周度聚合（2026-12-18）的结果是 `NO_CANDIDATE`，已有 3 个候选的平均配对日差约为 −0.010、−0.001、+0.0005 R，没有可用的改进。

借鉴 `self-evolving-agent-harness` 第 20 讲（GEPA 离线优化）的做法：模型提案，确定性程序在同样的数据上回放打分，把训练段的结果反馈给模型再提。验证段只用来筛选，从不给模型看。

## What Changes

- 新增 `evolve --search`：在硬预算内循环“模型提案 → Python 校验 → 开发段回放 → 反馈”，通过开发段门槛的再做一次向前验证，两关都过才写成候选并进现有队列。
- 新增提案模型的适配层。首版只接 Claude（`claude -p`，不给任何工具）；接口不绑定厂商，GPT 和 Gemini 以后各走一个变更。
- 模型只提结构化的小改动：引用哪个聚类、改哪一个白名单键、改成什么值、为什么。候选的其余字段由 Python 填。
- 模型只看开发段（2019-09-05 至 2023-12-29）的统计，不带日期、绝对价格、合约和内部 ID；向前验证段（2024 年）的数字、通过与否都不进提示词。
- 每次尝试都记账。筛选门槛按预登记的总尝试数上限校正，尝试用完就停；重新冻结基线不会重置次数。
- 新增两张表 `search_runs`、`search_trials`（编号 migration `0012`）。
- 搜索得到的候选在队列里按向前验证段的日差排序；模板和导入的候选排序不变。
- 新增 `ops --evolve-search` 和一份未安装的夜间定时任务样例。
- 不改变：`evolve` 缺省行为、候选白名单、风险上限、评测协议、发布与人工批准。搜索结果不会自动生效。

## Capabilities

### New Capabilities
- `evolve-search`：模型提案的搜索循环，包括模型能看到什么、提案格式、回放打分、两道门槛、预算、尝试记录和中断续跑。

### Modified Capabilities
- `evolve-aggregation`：“归纳输入入队”写明聚合本身不调用模型，模型调用只发生在 `evolve --search`。
- `candidate-ledger`：“α 额度统计”增加搜索尝试数和向前验证查看次数。
- `candidate-queue`：“预登记的排序”规定搜索来源的候选用向前验证段的日差作效应项。
- `ops-scheduling`：增加夜间搜索动作。

## Impact

- 代码：新增 `src/trading_agent/evolve/search.py`、`packet.py`、`proposer.py`、`search_config.py`；小改 `evolve/aggregate.py`（按日期段取 session）、`evolve/candidates.py`、`evolve/queue.py`、`ops/explain.py`（把 `claude -p` 调用抽成共用函数，行为不变）、`cli.py`。
- 配置与 schema：新增 `config/evolve_search.yaml`、`schemas/SearchProposal.schema.json`。
- 数据库：migration `0012_evolve_search.sql`，只加表。属于 `FROZEN_CONTRACT` 之后的编号 migration，要重跑全部既有测试。
- 不碰基线代码摘要（`strategies/`、`engine/` 等）、评测器摘要和发布服务摘要覆盖的文件，所以基线不用重建。
- 外部服务：开发段的聚合统计会发给 Anthropic。不发账户、人工成交、K 线或截止日之后的任何内容。
- 文档：`docs/evolve.md`、`docs/ops-runbook.md`、`docs/glossary.md`、`README.md`。
