# Proposal

## Why

进化链现在提不出新假设：候选只来自 `config/evolve.yaml` 的 3 个手写模板，回放结果也不会引出下一轮提案。最近一次周度聚合（2026-12-18）的结果是 `NO_CANDIDATE`，已有 3 个候选的平均配对日差约为 −0.010、−0.001、+0.0005 R，没有可用的改进。

借鉴 `self-evolving-agent-harness` 第 20 讲（GEPA 离线优化）的做法：模型提案，确定性程序在同样的数据上回放打分，把训练段的结果反馈给模型再提。验证段只用来筛选，从不给模型看。

## What Changes

- 新增 `evolve --search`：每次运行走一遍“起草 → Python 过滤 → 筛选 → 开发段回放”，结果反馈给下一次运行；通过开发段门槛的再做一次向前验证，两关都过才写成候选并进现有队列。
- 两个模型分工，省 Claude 用量：
  - 本地模型（Ollama，首选已安装的 `qwen3-coder:30b`）起草约 30 个改动，只连本机；
  - Claude（`claude -p`，不给任何工具）每次运行只调用 1 次，从草稿里挑选、补充并排序，定出要回放的不超过 10 个。
- 新增网页提案的导出和导入：把去标识的提示词导出成文件，你粘贴到 ChatGPT、Gemini 网页版，再把返回的 JSON 导入，与本地草稿一起参加筛选。不需要 API key。
- 按来源和模型统计漏斗：起草、合格、入选、过开发段、过验证、成为候选。只供你决定停用哪个模型，不自动停用。
- 模型只提结构化的小改动：引用哪个聚类、改哪一个白名单键、改成什么值、为什么。候选的其余字段由 Python 填。
- 模型只看开发段（2019-09-05 至 2023-12-29）的统计，不带日期、绝对价格、合约和内部 ID；向前验证段（2024 年）的数字、通过与否都不进提示词。
- 每次尝试都记账。筛选门槛按预登记的总尝试数上限校正，尝试用完就停；重新冻结基线不会重置次数。
- 新增五张表 `search_runs`、`search_packets`、`search_calls`、`search_proposals`、`search_trials`（编号 migration `0012`）。
- 搜索得到的候选在队列里按向前验证段的日差排序；模板和导入的候选排序不变。
- 新增 `ops --evolve-search` 和一份未安装的夜间定时任务样例。
- 不改变：`evolve` 缺省行为、候选白名单、风险上限、评测协议、发布与人工批准。搜索结果不会自动生效。

## Capabilities

### New Capabilities
- `evolve-search`：模型提案的搜索循环，包括模型能看到什么、起草与筛选的分工、网页提案的导出导入、回放打分、两道门槛、预算、尝试记录、模型贡献统计和中断续跑。

### Modified Capabilities
- `evolve-aggregation`：“归纳输入入队”写明聚合本身不调用模型，模型调用只发生在 `evolve --search`。
- `candidate-ledger`：“α 额度统计”增加搜索尝试数和向前验证查看次数。
- `candidate-queue`：“预登记的排序”规定搜索来源的候选用向前验证段的日差作效应项。
- `ops-scheduling`：增加夜间搜索动作。

## Impact

- 代码：新增 `src/trading_agent/evolve/search.py`、`packet.py`、`exchange.py`（网页导出导入）、`search_config.py`，以及 `ops/models.py`（Ollama 与 Claude 适配）、`ops/search.py`（接线与夜间任务）；小改 `evolve/aggregate.py`（按日期段取 session）、`evolve/candidates.py`、`evolve/queue.py`、`ops/explain.py`（把 `claude -p` 调用抽成共用函数，行为不变）、`cli.py`。
- 配置与 schema：新增 `config/evolve_search.yaml`、`schemas/SearchProposal.schema.json`、`schemas/SearchSelection.schema.json`。
- 数据库：migration `0012_evolve_search.sql`，只加表。属于 `FROZEN_CONTRACT` 之后的编号 migration，要重跑全部既有测试。
- 不碰基线代码摘要（`strategies/`、`engine/` 等）、评测器摘要和发布服务摘要覆盖的文件，所以基线不用重建。
- 依赖：本机的 Ollama 程序和模型；不加 Python 依赖，用标准库调用它的 HTTP 接口。
- 外部服务：开发段的聚合统计会发给 Anthropic；你手动粘贴时，同样的内容会到 OpenAI 和 Google。不发账户、人工成交、K 线或截止日之后的任何内容。
- 文档：`docs/evolve.md`、`docs/ops-runbook.md`、`docs/glossary.md`、`README.md`。
