# Tasks

## 1. 配置与存储

- [x] 1.1 新增 `config/evolve_search.yaml` 和 `evolve/search_config.py`，值按 design D9；测试覆盖缺键、非法值、非回环地址，并确认 `EvolveConfig.version` 不变
- [x] 1.2 新增 migration `0012_evolve_search.sql`（`search_runs`、`search_packets`、`search_calls`、`search_proposals`、`search_trials`）；`tests/test_storage.py` 验证新库和从 `0011` 升级都成功，既有表不变
- [x] 1.3 计数查询：按数据内容累计尝试和向前验证次数；测试验证换基线不清零

## 2. 模型输入与提案

- [x] 2.1 `aggregate.window` 加日期范围参数；测试验证搜索聚类的证据日全在开发段，且缺省调用的结果和输入摘要不变
- [x] 2.2 `evolve/packet.py` 用允许列表构建输入包并按上限裁剪；测试在样例里埋入日期、价格、合约、各类 ID 和 2024 年数字，断言都不出现
- [x] 2.3 新增 `SearchProposal`、`SearchSelection` 两个 schema 和起草、筛选两份提示词；测试验证多余字段、缺字段和超量提案被拒
- [x] 2.4 把 `ops/explain.py` 的 `claude -p` 调用抽成共用函数，在 `ops/models.py` 登记 `claude`；既有解释测试原样通过，新测试断言命令带 `--tools ""` 并记录实际 `model_id`
- [x] 2.5 `ops/models.py` 登记 `ollama`：schema 约束、输出上限、超时、本机模型核对；用假的本地 HTTP 服务测试正常、超时、坏 JSON 和云端模型被拒
- [x] 2.6 Ollama 的启动、停止和卸载；测试验证只停自己启动的进程，原有服务保留
- [x] 2.7 由提案组装 `Candidate` 并复用 `candidates.validate`；测试覆盖 `NOT_WHITELISTED`、`INVALID_VARIANT`、`EVIDENCE_NOT_IN_CLUSTER`、`DUPLICATE`

- [x] 2.8 `evolve/exchange.py` 与 CLI `--search-export`、`--search-import --source`；测试覆盖代码块包裹、`STALE_PACKET`、重复导入、部分不合格，并断言导入不调用模型也不回放
- [x] 2.9 在 `docs/evolve.md` 写网页粘贴步骤（含关闭训练选项的提醒）；用导出文件和手写的示例回复走通一遍

## 3. 打分与门槛

- [x] 3.1 开发段回放与逐日配对，复用 `baseline._run`；测试断言回放区间不越过开发段末日，重复运行复用结果
- [x] 3.2 开发段门槛（两条轨道、滑点、`TRACK_MISMATCH`）；测试用构造的日序列覆盖每条通过与拒绝路径
- [x] 3.3 向前验证：与 `queue.estimate` 共用运行标识，查看前先登记；测试验证次数上限，以及之后的估计直接复用
- [x] 3.4 过两关的写候选并入队，超过每次 3 个的留到下次；测试验证 `meta` 带全部来源和 `model_id`，台账事件齐全
- [x] 3.5 `queue.score` 对搜索来源用向前验证段日差；测试验证模板候选的分数不变
- [x] 3.6 `alpha_summary` 增加搜索统计；测试验证正式检验的 α 余额不受影响

## 4. 循环与命令

- [x] 4.1 `evolve/search.py`：起草、过滤、筛选、回放四步，全部停止条件和运行锁；用脚本化的假模型测试每种停止原因、筛选失败不回放、起草失败仍能继续、筛选输入不含来源
- [x] 4.2 中断续跑；测试在回放中途抛异常，重跑后只计一次
- [x] 4.3 验证结果不回流；测试断言向前验证失败后，下一次的起草和筛选提示词里都没有相关信息
- [x] 4.4 CLI `evolve --search [--max-trials N] [--dry-run]`，`--dry-run` 只打印输入包，不调用模型也不回放；CLI 测试覆盖与其他开关互斥
- [x] 4.5 搜索报告（Markdown 和 JSON）；测试验证含累计次数、余额、可检出效应标注和“不是盈利证据”
- [x] 4.6 各模型的漏斗统计，写进报告和 `evolve --ledger`；测试覆盖同一改动多来源各记一次，且统计不出现在提示词里
- [x] 4.7 更新 `docs/evolve.md`、`docs/glossary.md`、`README.md`，把“evolve 不调用模型”改为只有 `--search` 调用；照文档命令以合成数据跑通

## 5. 调度

- [x] 5.1 `ops --evolve-search`：禁跑时段、心跳、告警；测试覆盖启动时和运行中进入禁跑时段
- [x] 5.2 新增 `com.wenye.trading-agent-evolve-search.plist.example`（周一至周五 20:30 ET，不安装）并更新 `docs/ops-runbook.md`；`plutil -lint` 通过

## 6. 集成验证

- [ ] 6.1 `uv run pytest`、`uv run pytest -m realdata`、`openspec validate --all --strict` 全部通过
- [x] 6.2 `evaluate --digests` 与改动前比较，引擎、评测器、发布服务三个摘要都不变
- [x] 6.3 用同一份真实输入包比较候选本地模型（至少 `qwen3-coder:30b`，装了别的就一起比）各 5 次：合格率、重复率、超时率、耗时；只起草不回放，结果写进 `docs/evolve.md`
- [ ] 6.4 备份运行库后，先跑 `evolve --search --dry-run` 并把输入包给用户过目，再以 `--max-trials 2` 在真实数据上跑一次，汇报耗时、各模型的草稿与入选数和结果

## Workflow follow-up

- 用户看过小预算结果后，再决定是否跑满一晚和安装定时任务。
- 完成并合并后归档本 change。
