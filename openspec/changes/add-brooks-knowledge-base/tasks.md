# Tasks

按 CLAUDE.md 的分支流程：框架（第 1–4 组）一个 PR；之后每个蒸馏批次一个 PR。第 5 组起需要原书文件，没有原文就停在第 4 组，不得凭记忆写知识单元。

## 1. 目录、来源登记与进度台账

- [x] 1.1 在 `config/paths.yaml` 加 `books_root: ~/trading-agent-data/books`，`config.py` 读取它（可用环境变量覆盖，必须在项目外）；`test_config.py` 加用例：项目内路径被拒绝
- [x] 1.2 建 `docs/knowledge/brooks/` 骨架：`SOURCE_INDEX.md`（三本书各一节，sha256 和页码体系留空并标 `NOT_REGISTERED`）、`PROGRESS.yaml`（三本书章节全部 `UNPROCESSED`，章节列表等原书到了再填，先只列书）、`CHANGELOG.md`（v0.1.0 框架）、`README.md`（说明用途、边界和"有效性一律 UNVALIDATED"）；确认目录下没有原书文件

## 2. Schema

- [x] 2.1 写 `schemas/knowledge/source.schema.json`、`knowledge_unit.schema.json`（十类类型、十五个交易分类、出处结构、引用 ≤300 字符）；`tests/test_knowledge.py` 用手写的合法和不合法样例各验一遍
- [x] 2.2 写 `decision_rule.schema.json`（用户给的 15 个字段、五个优先级层级、阈值对象 `{value, unit, basis, source?}`、五维验证状态）和 `setup.schema.json`（用户列的 19 个字段，仓位只写方法，回测结果只能 `NOT_RUN`）；测试覆盖裸数字阈值、`AUTHOR_STATED` 缺出处、`effectiveness` 非 `UNVALIDATED` 且无证据
- [x] 2.3 写 `test_case.schema.json`（类别：正常、边界、反例、冲突、输入缺失、极端环境、未见样本；输入是结构化特征）和 `skill_output.schema.json` 的公共部分；测试覆盖未知类别被拒

## 3. 校验器与规则表推理器

- [x] 3.1 新建 `src/trading_agent/knowledge/`：载入目录、算规范化摘要（与文件顺序无关）、得出 `kb_version`；测试：内容不变摘要不变，改一个字段摘要变
- [x] 3.2 交叉检查：ID 唯一、所有引用存在、出处的书已登记、`AI_DERIVED` 有 `derived_from`、`RISK`／`CONTEXT` 规则和每个 Setup 的测试类别齐全、变更记录的依据不止一个案例、提示词和 Skill 文件里出现的 ID 都存在、每个 Skill 有输出 schema；每类错误一条测试
- [x] 3.3 规则表推理器：安全表达式子集（比较、与、或、非、`in`，不用 `eval`），按 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，输出 `LONG|SHORT|WAIT|NO_TRADE|INSUFFICIENT_INPUT` 和命中的规则 ID；测试：风险层否决入场、必需输入缺失得 `INSUFFICIENT_INPUT`、表达式里出现函数调用被拒
- [x] 3.4 校验器跑全部测试用例，结论与期望不符即失败；`--check-sources` 时才读 `books_root` 核对 sha256；测试确认默认模式不打开运行库、行情和保留集路径
- [x] 3.5 CLI 子命令 `knowledge validate [--check-sources] [--json]`，通过返回 0 并打印版本和摘要，失败返回非 0 并列出文件、ID、类别；`test_cli.py` 加用例；在 README 的命令表里补这一条

## 4. 人工轨输出接入与提示词骨架

- [x] 4.1 `PretradeCheck`、`ScanExplanation`、`SessionReview` 三个 schema 加可选 `knowledge_refs: {kb_version, ids[]}`；`engine/llm.py` 的 `validate_output` 在 schema 校验后查 ID 是否在加载的版本里，不在就按现有流程丢弃并告警；`test_llm.py` 加合法引用、不存在的 ID、版本不符、不带字段四个用例，并重跑全部既有 LLM 测试
- [x] 4.2 上下文构建可带知识摘要（ID、名称、结论、验证状态，不含引用原文），放在裁剪顺序的最前面；测试：超预算时先裁掉知识摘要并标记
- [x] 4.3 写 `MASTER_SYSTEM_PROMPT.md` 骨架（用户要求的 15 节，硬约束写明：以 Python 的 `signal_status`／`risk_status` 为准、只引用已有 ID、输入不足给 `WAIT`、`UNVALIDATED` 只用于研究和纸面、合约数量只引用 Python 算出的值）和 `EXECUTION_WORKFLOW.md`；`SKILLS/` 下建 8 个 Skill 目录（`SKILL.md` + `output.schema.json`，规则依赖暂空）；跑 `knowledge validate` 通过
- [x] 4.4 在 `docs/scan-plan-watch.md` 和 `docs/glossary.md` 补"知识库"相关术语和引用规则；CLAUDE.md 的相关段落同步一句；跑 `uv run pytest` 全量通过后按分支流程提 PR、合并

## 5. 原书登记（需要用户提供文件）

- [x] 5.1 用户把三本书放进 `books_root` 后，填 `SOURCE_INDEX.md`（版本、ISBN、sha256、页码体系）和 `PROGRESS.yaml` 的完整章节列表；`knowledge validate --check-sources` 通过
- [x] 5.2 抽取文本（PDF 用 `markitdown` 或 pdf 工具，输出放 scratchpad，不进仓库），把扫描图、无法识别的图表逐条记进台账的 `UNPARSEABLE`；确认台账没有遗漏的章节

## 6. 逐章蒸馏（每批一个 PR）

- [x] 6.1 *Trends*：按章分批写知识单元、规则、Setup 和测试用例，每批更新台账和变更记录，`knowledge validate` 通过后提 PR；每批列出 3 条以上供用户抽查出处的条目
- [x] 6.2 *Trading Ranges*：同 6.1
- [x] 6.3 *Reversals*：同 6.1
- [x] 6.4 确认三本书所有章节都是 `PROCESSED` 或带原因的 `UNPARSEABLE`；`knowledge validate` 通过

## 7. 融合与最终产物（三本书都处理完才开始）

- [x] 7.1 写 `KNOWLEDGE_MAP.md`（书、章节结构、主题依赖、作者假设和适用范围）和 `MENTAL_MODELS.md`（用户列的 12 个问题，每条带出处）；校验通过
- [x] 7.2 写 `CONFLICT_MATRIX.md`：三本书之间的分歧、书与 `docs/strategy-spec.md` 第三节（v1.0）和第四节（13 条草案）的分歧，无法解决的标 `UNRESOLVED`；不改 strategy-spec；校验通过
- [x] 7.3 补全 `MASTER_SYSTEM_PROMPT.md`、`EXECUTION_WORKFLOW.md` 和 8 个 Skill 的规则依赖、执行步骤、失败模式与测试用例；`discipline-guard` 的规则映射到已有纪律事件和 watch 规则名；校验通过
- [ ] 7.4 写 `VALIDATION_REPORT.md`：每条规则和 Setup 的五维状态统计，写明实际有效性全部 `UNVALIDATED`、回测全部 `NOT_RUN`，列出值得另开 change 做回放的候选 Setup；`uv run pytest` 全量通过后提 PR、合并

## Workflow follow-up

- 用户抽查来源忠实度，被抽查的条目由用户改为 `USER_REVIEWED`。
- 想回测某个 Setup：另开 change，按"人工代码分支、逐 bar 向量验收、独立基线建档"实现，只在开发段运行。
- 全部合并后归档本 change。
