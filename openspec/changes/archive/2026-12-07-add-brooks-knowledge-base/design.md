# Design

## Context

- 项目已有 `pa_brooks` v1.0（只实现 Spike 回调 H／L），以及 `docs/strategy-spec.md` 第四节的 13 条量化草案（全部未启用）。草案没有原书出处。
- 人工轨 LLM 输出走 `schemas/*.schema.json`，`additionalProperties: false`，由 `engine/llm.py` 的 `validate_output` 校验，不合格就丢弃。
- 已有依赖 `jsonschema`、`pyyaml`。
- 原书（Brooks *Trading Price Action* 三部曲）由用户稍后提供，目前机器上没有。
- 约束：Python 决定信号、风控和盈亏；未定量的形态转正式规则要走人工代码分支；2024-12-31 之后的行情不能用于开发。

## Goals / Non-Goals

**Goals：**
- 知识库是纯文件，可 diff、可 review、可确定性校验。
- 原书文件不进仓库，只登记摘要。
- 框架（schema、校验、空台账、提示词骨架）不依赖原文，可以先交付；逐章蒸馏按批次追加。
- 人工轨解释能引用规则 ID，引用错了就丢弃整条输出。

**Non-Goals：**
- 不做向量检索或 RAG 服务。检索就是按分类和 ID 过滤 YAML/JSONL。
- 不让知识库影响 `on_bar`、风控或成交。
- 不跑回测，也不写回测代码。Setup 的"回测参数"只登记映射到阶段 5 回放需要的配置键，供以后的独立 change 使用。
- 不做跨作者融合。三部曲同一作者，第五阶段的"多书融合"只在三本书之间、以及书与项目策略规格之间做。

## Decisions

### D1 目录与格式

`docs/knowledge/brooks/` 下按用户列的文件名，另加 `SETUPS.yaml`、`PROGRESS.yaml`，以及实施时补的三个机器可读文件：`kb.yaml`（名称和语义版本）、`SOURCES.yaml`（原书登记，`SOURCE_INDEX.md` 是给人看的同一份内容）、`ARCHIVE.jsonl`（被取代的旧版本条目，只追加，用来满足"旧版本保留"）。`CHANGELOG.md` 每条记录带一个 yaml 块，校验器据此检查依据和版本。用 JSONL 放大量条目（知识单元、测试用例），一行一条，方便逐批追加和 diff；规则和 Setup 用 YAML，字段多、需要注释、需要人读。
*备选*：全部放 SQLite。否决：知识库要人工 review，文件 diff 比表更直观；也避免碰 FROZEN_CONTRACT。

### D2 ID 规则

`KU-<分类缩写>-<书>-<序号>`（知识单元）、`R-<层级>-<序号>`（规则）、`S-<序号>`（Setup）、`T-<目标 ID>-<类别>-<序号>`（测试）、`MM-<序号>`、`C-<序号>`（冲突）。书代码 `TR`、`RG`、`RV`。ID 一经发布不复用；修改只加 `version`。

### D3 出处结构

```yaml
source:
  - book: TR          # 必须在 SOURCE_INDEX 登记
    chapter: "18"
    locator: {kind: page, value: "312-314"}   # 或 {kind: location, value: "4520"}
    quote: "..."      # 可选，≤300 字符
  origin: BOOK | AI_DERIVED
  derived_from: [KU-...]   # AI_DERIVED 时必填
```
300 字符上限兼顾两点：核对出处够用，又避免把大段受版权保护的原文搬进仓库。

### D4 阈值标记

阈值写成对象 `{value, unit, basis: AUTHOR_STATED|PARAMETER_TO_TEST, source?}`，不允许裸数字。校验器遍历规则和 Setup 里所有数值字段，裸数字直接报错。Brooks 原书大多是描述性措辞（如"大部分"、"很强"），所以绝大多数阈值会是 `PARAMETER_TO_TEST`，这符合预期。

### D5 验证状态

```yaml
validation:
  logic: UNCHECKED | LOGIC_CHECKED          # 测试用例全过才能写 LOGIC_CHECKED
  source_fidelity: UNREVIEWED | USER_REVIEWED
  effectiveness: UNVALIDATED                # 这个 change 里只允许这一个值
  reproducibility: UNCHECKED | DETERMINISTIC
  generalization: UNVALIDATED
  evidence: []                              # 将来指向 reports/ 下的评测报告
```
`effectiveness` 想改成别的值，必须在 `evidence` 里引用一份项目评测报告路径。校验器只检查路径存在，不解读报告内容。真正的晋级走阶段 8 流程，不在知识库里发生。`source_fidelity` 只能由用户抽查后改为 `USER_REVIEWED`，模型自己不能改。

### D6 规则推理器（只用于测试用例）

校验器带一个很小的规则表推理器：输入是测试用例里的结构化特征（如 `always_in: BEAR`、`consecutive_bear_bars: 4`），按层级 `RISK > CONTEXT > SETUP > TRIGGER > EXECUTION` 求值，输出 `LONG|SHORT|WAIT|NO_TRADE|INSUFFICIENT_INPUT` 和命中的规则 ID。条件只允许一个小的表达式子集（比较、与、或、非、`in`），不用 `eval`。
具体合成规则：任何 `FORBID_ALL` 命中 → `NO_TRADE`；`RISK`／`CONTEXT` 层缺必需输入（值为 null 也算缺）→ `INSUFFICIENT_INPUT`；有入场候选但全被禁止 → `NO_TRADE`；有 `WAIT` 命中 → `WAIT`；只剩一个方向 → 该方向；两个方向或没有候选 → `WAIT`。`ENTER_*` 只允许出现在 `SETUP`／`TRIGGER` 层。持仓管理另给 `EXIT`／`HOLD`／`NONE`，`FLAG` 规则给出纪律标记（名字与 glossary 的纪律事件、watch 规则一致）。
测试用例用 `scope_rules` 指定参与求值的规则子集，新增规则不会意外改变已有用例的结论。除 `0` 以外不许在条件里写数字字面量，所有数值经 `thr.<名>` 引用阈值对象。
它**不是**策略：不读 K 线、不接扫描器、不产生 OrderIntent。作用只是证明规则表自洽、优先级生效、测试用例可复现。
*备选*：只写自然语言规则、不可执行。否决：那样"逻辑正确性"就没法检验。

### D7 Agent 提示词和 Skills

- `MASTER_SYSTEM_PROMPT.md` 含用户要求的 15 节。最终决策枚举保留 `LONG/SHORT/WAIT/NO_TRADE` 供独立阅读时使用，但写明在项目内调用时，模型只输出 `knowledge_refs` 和纪律提醒，结论以 Python 给出的 `signal_status`、`risk_status` 为准。
- `SKILLS/<name>/` 每个目录有 `SKILL.md` 和 `output.schema.json`。首批 Skill：`market-context`、`always-in`、`trend-pullback`、`trading-range`、`breakout-and-failure`、`reversal`、`trade-management`、`discipline-guard`。`discipline-guard` 对应用户的三个重点：连续抄底、过早卖出、延迟止损，并映射到 glossary 里已有的纪律事件和 watch 规则名。
- 这些 Skill 是知识库里的文档，不安装到 `~/.claude/skills`，以免和已有的 `brooks-intraday` 冲突。

### D8 接入人工轨输出

三个 schema 加可选的 `knowledge_refs: {kb_version, ids[]}`。`validate_output` 在 schema 校验之后再查 ID 是否存在于加载的版本。知识库在进程启动时按 `kb_version` 载入一次，只读。上下文里只放 ID、名称、结论和验证状态（见 llm-context-contract 增量）。
知识库版本只随输出里的 `knowledge_refs.kb_version` 记录。版本元组的 `prompt_version` 现在多数调用传 `None`（见 `engine/versions.py`、`scan.py`），这次不改它的含义，也不新增版本元组字段，不碰 FROZEN_CONTRACT。以后要把知识库版本并入 `prompt_version`，另开 change。

### D9 原书存放

`config/paths.yaml` 加 `books_root: ~/trading-agent-data/books`。校验器只在 `--check-sources` 时读这个目录算 sha256；默认校验不读原书，CI 和测试不依赖原书存在。

### D10 蒸馏批次

一批一章（或一章里的几节），流程：读原文 → 写知识单元 → 更新台账 → 跑校验 → 提交。每批独立 PR，便于用户按章抽查来源忠实度。三本书全部 `PROCESSED`（或 `UNPARSEABLE` 有原因）之后，才写思维模型、冲突矩阵、跨书框架和最终提示词。

## Risks / Trade-offs

- [模型凭记忆"补写"原书没有的内容] → 每条必须带页码；用户按批抽查，台账记录抽查结果；没有原文时校验器拒绝 `origin: BOOK` 的条目（来源登记里没有该书）。
- [版权：仓库里出现大段原文] → 引用 300 字符上限，校验强制；原书文件留在仓库外。
- [知识库被当成交易信号] → 不接 `on_bar`；所有有效性都是 `UNVALIDATED`；提示词硬约束写明以 Python 结论为准。
- [三部曲很长（约 1500 页），蒸馏耗时、token 成本高] → 分批、每批可单独合并；中途停下不影响已合并的部分。
- [Brooks 大量描述性判断，量化定义容易过拟合] → 一律 `PARAMETER_TO_TEST`；与 `strategy-spec.md` 第四节的草案冲突时只登记，不改草案。
- [给 schema 加字段] → 字段可选，旧输出照样合法；现有 `test_llm.py` 全部重跑。

## Migration Plan

纯新增。回滚：撤掉 PR；三个 schema 的可选字段删掉后旧输出不受影响。已保存的带 `knowledge_refs` 的输出只是多一个字段，读取方不依赖它。

## Open Questions

- 用户提供的是哪个版本的电子书（印刷页码还是 Kindle 位置），等文件到了填进 `SOURCE_INDEX.md`，不影响框架。
- 来源忠实度抽查的比例（例如每批抽 10%），用户可以之后定；默认每批至少抽 3 条。
