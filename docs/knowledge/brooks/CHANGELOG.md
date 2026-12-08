# 变更记录

每条记录带一个 yaml 块：`version`、`date`、`changes`（每项 `id`、`kind`：`ADDED`／`MODIFIED`／`DEPRECATED`／`STRUCTURAL`）、`reason`、`evidence`（每项 `kind`：`SOURCE`／`CASE`／`REPORT`／`STRUCTURAL`，加 `ref`）。

修改规则或 Setup（`MODIFIED`）时，依据不能只有一个 `CASE`。

## 0.1.0 — 框架

```yaml
version: 0.1.0
date: 2026-12-06
changes:
  - {id: FRAMEWORK, kind: STRUCTURAL}
reason: 建立目录、schema、校验命令和空的进度台账。原书尚未登记，没有任何知识条目。
evidence:
  - {kind: STRUCTURAL, ref: openspec/changes/add-brooks-knowledge-base}
```

## 0.1.1 — 登记原书

```yaml
version: 0.1.1
date: 2026-12-06
changes:
  - {id: SOURCES, kind: STRUCTURAL}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 登记三本中文译本 PDF 的 sha256、版本和页码体系；按目录列出全部章节（含 PDF 页码范围），全部 UNPROCESSED；记录图表图像和空白页。仍没有知识条目。
evidence:
  - {kind: STRUCTURAL, ref: "books_root 下三份 PDF，sha256 见 SOURCES.yaml"}
```

## 0.2.0 — 趋势篇第一批（导论、第 1–3 章）

```yaml
version: 0.2.0
date: 2026-12-06
changes:
  - {id: KU-STR-TR-001, kind: ADDED}
  - {id: KU-REG-TR-001, kind: ADDED}
  - {id: KU-RSK-TR-001, kind: ADDED}
  - {id: KU-RSK-TR-002, kind: ADDED}
  - {id: KU-PSY-TR-001, kind: ADDED}
  - {id: KU-ENT-TR-001, kind: ADDED}
  - {id: KU-NTC-TR-001, kind: ADDED}
  - {id: KU-PSY-TR-002, kind: ADDED}
  - {id: KU-REV-TR-001, kind: ADDED}
  - {id: KU-TRC-TR-001, kind: ADDED}
  - {id: KU-STR-TR-002, kind: ADDED}
  - {id: KU-STR-TR-003, kind: ADDED}
  - {id: KU-STR-TR-004, kind: ADDED}
  - {id: KU-STR-TR-005, kind: ADDED}
  - {id: KU-STR-TR-009, kind: ADDED}
  - {id: KU-REV-TR-002, kind: ADDED}
  - {id: KU-REV-TR-003, kind: ADDED}
  - {id: KU-REV-TR-004, kind: ADDED}
  - {id: KU-STR-TR-006, kind: ADDED}
  - {id: KU-STR-TR-007, kind: ADDED}
  - {id: KU-BRK-TR-001, kind: ADDED}
  - {id: KU-TRC-TR-002, kind: ADDED}
  - {id: KU-FBO-TR-001, kind: ADDED}
  - {id: KU-STR-TR-008, kind: ADDED}
  - {id: KU-REV-TR-005, kind: ADDED}
  - {id: KU-AID-TR-001, kind: ADDED}
  - {id: KU-POS-TR-001, kind: ADDED}
  - {id: KU-LIQ-TR-001, kind: ADDED}
  - {id: KU-LIQ-TR-002, kind: ADDED}
  - {id: KU-ENT-TR-002, kind: ADDED}
  - {id: KU-REG-TR-002, kind: ADDED}
  - {id: KU-PSY-TR-003, kind: ADDED}
  - {id: KU-NTC-TR-002, kind: ADDED}
  - {id: R-RISK-001, kind: ADDED}
  - {id: R-CTX-001, kind: ADDED}
  - {id: R-CTX-002, kind: ADDED}
  - {id: R-CTX-003, kind: ADDED}
  - {id: R-TRG-001, kind: ADDED}
  - {id: R-TRG-002, kind: ADDED}
  - {id: R-EXE-001, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第一部分导论和第 1–3 章（PDF 第 70–110 页）。规则侧重防止逆势抄底、止损大于目标和过早离场。全部 UNVALIDATED；测试用例只是合成的逻辑检查。
evidence:
  - {kind: SOURCE, ref: "TR PDF 70-110"}
```

## 0.3.0 — TR-B2 趋势篇第二批（第 4–5 章）

```yaml
version: 0.3.0
date: 2026-12-06
changes:
  - {id: KU-ENT-TR-003, kind: ADDED}
  - {id: KU-PSY-TR-004, kind: ADDED}
  - {id: KU-ENT-TR-004, kind: ADDED}
  - {id: KU-ENT-TR-005, kind: ADDED}
  - {id: KU-REV-TR-006, kind: ADDED}
  - {id: KU-REV-TR-010, kind: ADDED}
  - {id: KU-ENT-TR-006, kind: ADDED}
  - {id: KU-STR-TR-010, kind: ADDED}
  - {id: KU-ENT-TR-007, kind: ADDED}
  - {id: KU-REV-TR-007, kind: ADDED}
  - {id: KU-REV-TR-008, kind: ADDED}
  - {id: KU-REV-TR-009, kind: ADDED}
  - {id: KU-RSK-TR-003, kind: ADDED}
  - {id: KU-REV-TR-011, kind: ADDED}
  - {id: KU-POS-TR-002, kind: ADDED}
  - {id: KU-TRC-TR-003, kind: ADDED}
  - {id: KU-BRK-TR-002, kind: ADDED}
  - {id: KU-RNG-TR-001, kind: ADDED}
  - {id: R-SET-001, kind: ADDED}
  - {id: R-SET-002, kind: ADDED}
  - {id: R-SET-003, kind: ADDED}
  - {id: R-SET-004, kind: ADDED}
  - {id: R-TRG-003, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 4 章（信号棒、入场棒、架构）和第 5 章（反转棒）。规则侧重逆势入场的结构前提和反转棒质量。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 111-126"}
```

## 0.4.0 — TR-B3 趋势篇第三批（第 6 章）

```yaml
version: 0.4.0
date: 2026-12-06
changes:
  - {id: KU-ENT-TR-008, kind: ADDED}
  - {id: KU-RSK-TR-004, kind: ADDED}
  - {id: KU-TRC-TR-004, kind: ADDED}
  - {id: KU-REV-TR-012, kind: ADDED}
  - {id: KU-ENT-TR-009, kind: ADDED}
  - {id: KU-RNG-TR-002, kind: ADDED}
  - {id: KU-REV-TR-013, kind: ADDED}
  - {id: KU-STR-TR-011, kind: ADDED}
  - {id: KU-RNG-TR-003, kind: ADDED}
  - {id: KU-BRK-TR-003, kind: ADDED}
  - {id: KU-PSY-TR-005, kind: ADDED}
  - {id: KU-BRK-TR-004, kind: ADDED}
  - {id: KU-FBO-TR-002, kind: ADDED}
  - {id: KU-TRC-TR-005, kind: ADDED}
  - {id: KU-TRC-TR-009, kind: ADDED}
  - {id: KU-LIQ-TR-003, kind: ADDED}
  - {id: KU-STR-TR-012, kind: ADDED}
  - {id: KU-TRC-TR-006, kind: ADDED}
  - {id: KU-RNG-TR-004, kind: ADDED}
  - {id: KU-TRC-TR-007, kind: ADDED}
  - {id: KU-REV-TR-014, kind: ADDED}
  - {id: KU-REV-TR-015, kind: ADDED}
  - {id: KU-REV-TR-016, kind: ADDED}
  - {id: KU-REV-TR-017, kind: ADDED}
  - {id: KU-NTC-TR-003, kind: ADDED}
  - {id: KU-TRC-TR-008, kind: ADDED}
  - {id: KU-EXT-TR-001, kind: ADDED}
  - {id: KU-RNG-TR-005, kind: ADDED}
  - {id: KU-REV-TR-018, kind: ADDED}
  - {id: KU-REV-TR-019, kind: ADDED}
  - {id: KU-POS-TR-003, kind: ADDED}
  - {id: KU-POS-TR-004, kind: ADDED}
  - {id: R-TRG-004, kind: ADDED}
  - {id: R-TRG-005, kind: ADDED}
  - {id: R-SET-005, kind: ADDED}
  - {id: R-SET-006, kind: ADDED}
  - {id: R-TRG-006, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 6 章（信号棒：其他类型）。规则侧重强趋势中逆势只做二次入场、均线附近重叠区和区间中部不入场、重叠反转棒按双棒反转入场。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 127-170"}
```

## 0.5.0 — TR-B4 趋势篇第四批（第 7–12 章）

```yaml
version: 0.5.0
date: 2026-12-06
changes:
  - {id: KU-STR-TR-013, kind: ADDED}
  - {id: KU-RSK-TR-005, kind: ADDED}
  - {id: KU-ENT-TR-010, kind: ADDED}
  - {id: KU-RNG-TR-006, kind: ADDED}
  - {id: KU-REV-TR-020, kind: ADDED}
  - {id: KU-RNG-TR-007, kind: ADDED}
  - {id: KU-REG-TR-003, kind: ADDED}
  - {id: KU-TRC-TR-010, kind: ADDED}
  - {id: KU-ENT-TR-011, kind: ADDED}
  - {id: KU-POS-TR-005, kind: ADDED}
  - {id: KU-POS-TR-006, kind: ADDED}
  - {id: KU-RSK-TR-006, kind: ADDED}
  - {id: KU-RSK-TR-007, kind: ADDED}
  - {id: KU-STR-TR-014, kind: ADDED}
  - {id: KU-ENT-TR-012, kind: ADDED}
  - {id: KU-REV-TR-021, kind: ADDED}
  - {id: KU-ENT-TR-013, kind: ADDED}
  - {id: KU-PSY-TR-006, kind: ADDED}
  - {id: KU-STR-TR-015, kind: ADDED}
  - {id: KU-REG-TR-004, kind: ADDED}
  - {id: R-SET-007, kind: ADDED}
  - {id: R-SET-008, kind: ADDED}
  - {id: R-CTX-004, kind: ADDED}
  - {id: R-CTX-005, kind: ADDED}
  - {id: R-TRG-007, kind: ADDED}
  - {id: R-EXE-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 7–12 章（外包棒、收盘价、ETF 与倒数图、二次入场、迟到和错过的入场、形态演变）。规则侧重强动能后不首次逆势、H2/L2 需要早期强势、入场棒收盘前不收紧止损。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 171-198"}
```

## 0.6.0 — TR-B5 趋势篇第五批（第二部分导论、第 13–14 章）

```yaml
version: 0.6.0
date: 2026-12-06
changes:
  - {id: KU-STR-TR-016, kind: ADDED}
  - {id: KU-TRC-TR-011, kind: ADDED}
  - {id: KU-REV-TR-022, kind: ADDED}
  - {id: KU-TRC-TR-012, kind: ADDED}
  - {id: KU-REV-TR-023, kind: ADDED}
  - {id: KU-PSY-TR-007, kind: ADDED}
  - {id: KU-STR-TR-017, kind: ADDED}
  - {id: KU-TRC-TR-013, kind: ADDED}
  - {id: KU-REV-TR-024, kind: ADDED}
  - {id: KU-REV-TR-025, kind: ADDED}
  - {id: KU-REV-TR-026, kind: ADDED}
  - {id: KU-PSY-TR-008, kind: ADDED}
  - {id: KU-PSY-TR-009, kind: ADDED}
  - {id: KU-STR-TR-018, kind: ADDED}
  - {id: KU-TRC-TR-015, kind: ADDED}
  - {id: KU-ENT-TR-014, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第二部分导论、第 13 章（趋势线）和第 14 章（趋势通道线）。本批只写知识单元，没有新增规则：逆势前提已由 R-SET-001/002 覆盖，第 14 章把通道线过冲反转也列为逆势前提，和第 4 章的差异记入 KU-REV-TR-026 的待解问题。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 199-219"}
```

## 0.7.0 — TR-B6 趋势篇第六批（第 15 章）

```yaml
version: 0.7.0
date: 2026-12-06
changes:
  - {id: KU-TRC-TR-016, kind: ADDED}
  - {id: KU-TRC-TR-017, kind: ADDED}
  - {id: KU-LIQ-TR-004, kind: ADDED}
  - {id: KU-RNG-TR-008, kind: ADDED}
  - {id: KU-AID-TR-002, kind: ADDED}
  - {id: KU-ENT-TR-015, kind: ADDED}
  - {id: KU-REV-TR-027, kind: ADDED}
  - {id: KU-REV-TR-028, kind: ADDED}
  - {id: KU-REV-TR-029, kind: ADDED}
  - {id: KU-REV-TR-030, kind: ADDED}
  - {id: KU-EXT-TR-002, kind: ADDED}
  - {id: KU-BRK-TR-005, kind: ADDED}
  - {id: KU-TRC-TR-018, kind: ADDED}
  - {id: KU-POS-TR-007, kind: ADDED}
  - {id: R-CTX-006, kind: ADDED}
  - {id: R-CTX-007, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 15 章（通道）。新增总在场内方向规则：方向确定时不做反向交易。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 220-245"}
```

## 0.8.0 — TR-B7 趋势篇第七批（第 16–17 章）

```yaml
version: 0.8.0
date: 2026-12-06
changes:
  - {id: KU-TRC-TR-019, kind: ADDED}
  - {id: KU-ENT-TR-016, kind: ADDED}
  - {id: KU-TRC-TR-020, kind: ADDED}
  - {id: KU-RNG-TR-009, kind: ADDED}
  - {id: KU-BRK-TR-006, kind: ADDED}
  - {id: KU-REV-TR-031, kind: ADDED}
  - {id: KU-PSY-TR-010, kind: ADDED}
  - {id: KU-RSK-TR-008, kind: ADDED}
  - {id: KU-RNG-TR-010, kind: ADDED}
  - {id: KU-REV-TR-032, kind: ADDED}
  - {id: KU-TRC-TR-021, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 16 章（微型通道）和第 17 章（水平线）。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 246-266"}
```

## 0.9.0 — TR-B8 趋势篇第八批（第三部分导论、第 18–20 章）

```yaml
version: 0.9.0
date: 2026-12-06
changes:
  - {id: KU-TRC-TR-022, kind: ADDED}
  - {id: KU-REV-TR-033, kind: ADDED}
  - {id: KU-PSY-TR-011, kind: ADDED}
  - {id: KU-STR-TR-019, kind: ADDED}
  - {id: KU-REV-TR-034, kind: ADDED}
  - {id: KU-REG-TR-005, kind: ADDED}
  - {id: KU-REV-TR-035, kind: ADDED}
  - {id: KU-ENT-TR-017, kind: ADDED}
  - {id: KU-POS-TR-008, kind: ADDED}
  - {id: KU-AID-TR-003, kind: ADDED}
  - {id: KU-PSY-TR-012, kind: ADDED}
  - {id: KU-EXT-TR-003, kind: ADDED}
  - {id: KU-RSK-TR-009, kind: ADDED}
  - {id: KU-ENT-TR-018, kind: ADDED}
  - {id: KU-TRC-TR-023, kind: ADDED}
  - {id: KU-TRC-TR-024, kind: ADDED}
  - {id: KU-STR-TR-020, kind: ADDED}
  - {id: KU-NTC-TR-004, kind: ADDED}
  - {id: R-CTX-008, kind: ADDED}
  - {id: R-CTX-009, kind: ADDED}
  - {id: KU-REV-TR-026, kind: MODIFIED}
  - {id: KU-POS-TR-007, kind: MODIFIED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第三部分导论和第 18–20 章（趋势交易范例、强趋势的征兆、两条腿）。新增“没有更高低点不做多、没有更低高点不做空”两条规则；按用户 2026-12-06 的决定更新 KU-REV-TR-026、KU-POS-TR-007 的待解问题。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 267-308"}
```

## 0.9.1 — 用户决定：人工轨不采用大波幅日放大止损

```yaml
version: 0.9.1
date: 2026-12-06
changes:
  - {id: KU-RSK-TR-008, kind: MODIFIED}
reason: 用户 2026-12-06 决定人工轨不采用大波幅日放大止损的做法。KU-RSK-TR-008 升为 v2，使用方法、不适用场景和待解问题改为记录这一决定；v1 归档。原文出处不变。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 259"}
```

## 0.9.2 — 用户确认：原书 11:30 是太平洋时间

```yaml
version: 0.9.2
date: 2026-12-06
changes:
  - {id: KU-TRC-TR-021, kind: MODIFIED}
reason: 用户 2026-12-06 确认原书的 11:30 是太平洋时间。KU-TRC-TR-021 升为 v2，定义写明 11:30 PT 即 14:30 ET，量化候选改为作者给出的 14:30 ET；v1 归档。原文出处不变。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 266"}
```

## 0.10.0 — TR-B9 趋势篇第九批（第四部分导论、第 21 章）

```yaml
version: 0.10.0
date: 2026-12-06
changes:
  - {id: KU-NTC-TR-005, kind: ADDED}
  - {id: KU-REG-TR-006, kind: ADDED}
  - {id: KU-TRC-TR-025, kind: ADDED}
  - {id: KU-TRC-TR-026, kind: ADDED}
  - {id: KU-REV-TR-036, kind: ADDED}
  - {id: KU-EXT-TR-004, kind: ADDED}
  - {id: KU-TRC-TR-027, kind: ADDED}
  - {id: KU-REV-TR-037, kind: ADDED}
  - {id: KU-REV-TR-038, kind: ADDED}
  - {id: KU-BRK-TR-007, kind: ADDED}
  - {id: R-RISK-002, kind: ADDED}
  - {id: R-RISK-003, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第四部分导论和第 21 章（尖峰和通道趋势）。新增“当日逆势交易已达上限时不再逆势”两条风险规则。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 309-339"}
```

## 0.11.0 — TR-B10 趋势篇第十批（第 22–23 章）

```yaml
version: 0.11.0
date: 2026-12-06
changes:
  - {id: KU-REG-TR-007, kind: ADDED}
  - {id: KU-EXT-TR-005, kind: ADDED}
  - {id: KU-REV-TR-039, kind: ADDED}
  - {id: KU-RNG-TR-011, kind: ADDED}
  - {id: KU-REG-TR-008, kind: ADDED}
  - {id: KU-TRC-TR-028, kind: ADDED}
  - {id: KU-PSY-TR-013, kind: ADDED}
  - {id: KU-RSK-TR-010, kind: ADDED}
  - {id: KU-NTC-TR-006, kind: ADDED}
  - {id: KU-ENT-TR-019, kind: ADDED}
  - {id: KU-PSY-TR-014, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 22 章（趋势型交易区间日）和第 23 章（开盘起趋势和小幅回撤趋势）。原书钟点按太平洋时间换算为 ET。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 340-387"}
```

## 0.12.0 — TR-B11 趋势篇第十一批（第 24–26 章）

```yaml
version: 0.12.0
date: 2026-12-06
changes:
  - {id: KU-REV-TR-040, kind: ADDED}
  - {id: KU-PSY-TR-015, kind: ADDED}
  - {id: KU-REG-TR-009, kind: ADDED}
  - {id: KU-FBO-TR-003, kind: ADDED}
  - {id: KU-TRC-TR-029, kind: ADDED}
  - {id: KU-TRC-TR-030, kind: ADDED}
  - {id: KU-REV-TR-041, kind: ADDED}
  - {id: KU-REV-TR-042, kind: ADDED}
  - {id: KU-ENT-TR-020, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇第 24 章（反转日）、第 25 章（趋势恢复日）和第 26 章（台阶形态）。原书钟点按太平洋时间换算为 ET；逆势限价逐步加仓按已定的严格版本不采用。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 388-405"}
```

## 0.13.0 — TR-B12 趋势篇第十二批（卷首与卷尾）

```yaml
version: 0.13.0
date: 2026-12-06
changes:
  - {id: KU-RSK-TR-011, kind: ADDED}
  - {id: KU-NTC-TR-007, kind: ADDED}
  - {id: KU-AID-TR-004, kind: ADDED}
  - {id: KU-REV-TR-043, kind: ADDED}
  - {id: KU-REG-TR-010, kind: ADDED}
  - {id: KU-PSY-TR-016, kind: ADDED}
  - {id: KU-REV-TR-044, kind: ADDED}
  - {id: KU-ENT-TR-021, kind: ADDED}
  - {id: KU-PSY-TR-017, kind: ADDED}
  - {id: KU-STR-TR-021, kind: ADDED}
  - {id: KU-BRK-TR-008, kind: ADDED}
  - {id: KU-REV-TR-045, kind: ADDED}
  - {id: KU-STR-TR-022, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 蒸馏趋势篇卷首（术语表、序言、强势征兆、K 线计数）。卷尾（PDF 第 406–407 页）只有作者简介、伙伴网站和省略的索引，没有交易知识，标为 PROCESSED、不出条目。全部 UNVALIDATED。
evidence:
  - {kind: SOURCE, ref: "TR PDF 6-407"}
```

## 0.14.0 — TR-S1 趋势篇 Setup 批（四个顺势 Setup）

```yaml
version: 0.14.0
date: 2026-12-06
changes:
  - {id: R-SET-009, kind: ADDED}
  - {id: R-SET-010, kind: ADDED}
  - {id: R-SET-011, kind: ADDED}
  - {id: R-SET-012, kind: ADDED}
  - {id: R-SET-013, kind: ADDED}
  - {id: R-SET-014, kind: ADDED}
  - {id: R-SET-015, kind: ADDED}
  - {id: R-SET-016, kind: ADDED}
  - {id: S-001, kind: ADDED}
  - {id: S-002, kind: ADDED}
  - {id: S-003, kind: ADDED}
  - {id: S-004, kind: ADDED}
reason: 趋势篇 12 批没有建 Setup，按 6.1 补一批：从已有条目里挑原书讲得最具体的四个顺势架构，配入场规则和测试用例；全部 UNVALIDATED，回测 NOT_RUN
evidence:
  - {kind: SOURCE, ref: "TR PDF 60-372"}
```

## 0.15.0 — RG-B1 区间篇第一批（第一部分导论与第 1 章）

```yaml
version: 0.15.0
date: 2026-12-06
changes:
  - {id: KU-BRK-RG-001, kind: ADDED}
  - {id: KU-BRK-RG-002, kind: ADDED}
  - {id: KU-RNG-RG-001, kind: ADDED}
  - {id: KU-PSY-RG-001, kind: ADDED}
  - {id: KU-FBO-RG-001, kind: ADDED}
  - {id: KU-STR-RG-001, kind: ADDED}
  - {id: KU-TRC-RG-001, kind: ADDED}
  - {id: KU-REV-RG-001, kind: ADDED}
  - {id: KU-REG-RG-001, kind: ADDED}
  - {id: KU-BRK-RG-003, kind: ADDED}
  - {id: KU-BRK-RG-004, kind: ADDED}
  - {id: KU-BRK-RG-005, kind: ADDED}
  - {id: KU-REV-RG-002, kind: ADDED}
  - {id: KU-EXT-RG-001, kind: ADDED}
  - {id: KU-ENT-RG-001, kind: ADDED}
  - {id: KU-RSK-RG-001, kind: ADDED}
  - {id: KU-ENT-RG-002, kind: ADDED}
  - {id: KU-ENT-RG-003, kind: ADDED}
  - {id: KU-EXT-RG-002, kind: ADDED}
  - {id: KU-PSY-RG-002, kind: ADDED}
  - {id: R-CTX-010, kind: ADDED}
  - {id: R-CTX-011, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第一批：第一部分导论（突破的基本规律）与第 1 章（突破交易范例）
evidence:
  - {kind: SOURCE, ref: "RG PDF 3-24"}
```

## 0.16.0 — RG-B2 区间篇第二批（第 2 章：突破强弱的征兆）

```yaml
version: 0.16.0
date: 2026-12-06
changes:
  - {id: KU-BRK-RG-006, kind: ADDED}
  - {id: KU-FBO-RG-002, kind: ADDED}
  - {id: KU-BRK-RG-007, kind: ADDED}
  - {id: KU-RNG-RG-002, kind: ADDED}
  - {id: KU-TRC-RG-002, kind: ADDED}
  - {id: KU-EXT-RG-003, kind: ADDED}
  - {id: KU-ENT-RG-004, kind: ADDED}
  - {id: KU-POS-RG-001, kind: ADDED}
  - {id: KU-FBO-RG-003, kind: ADDED}
  - {id: KU-STR-RG-002, kind: ADDED}
  - {id: KU-NTC-RG-001, kind: ADDED}
  - {id: KU-BRK-RG-008, kind: ADDED}
  - {id: KU-TRC-RG-003, kind: ADDED}
  - {id: R-TRG-008, kind: ADDED}
  - {id: R-TRG-009, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二批：第 2 章突破强弱的征兆
evidence:
  - {kind: SOURCE, ref: "RG PDF 25-40"}
```

## 0.17.0 — RG-B3 区间篇第三批（第 3–4 章：初始突破与强趋势中的突破入场）

```yaml
version: 0.17.0
date: 2026-12-06
changes:
  - {id: KU-PSY-RG-003, kind: ADDED}
  - {id: KU-FBO-RG-004, kind: ADDED}
  - {id: KU-EXT-RG-004, kind: ADDED}
  - {id: KU-LIQ-RG-001, kind: ADDED}
  - {id: KU-TRC-RG-004, kind: ADDED}
  - {id: KU-PSY-RG-004, kind: ADDED}
  - {id: KU-REV-RG-004, kind: ADDED}
  - {id: KU-REV-RG-005, kind: ADDED}
  - {id: KU-STR-RG-003, kind: ADDED}
  - {id: KU-ENT-RG-005, kind: ADDED}
  - {id: KU-EXT-RG-005, kind: ADDED}
  - {id: KU-REG-RG-002, kind: ADDED}
  - {id: KU-NTC-RG-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第三批：第 3 章初始突破、第 4 章现有强趋势中的突破入场；PDF 第 44 页为空白页
evidence:
  - {kind: SOURCE, ref: "RG PDF 41-54"}
```

## 0.18.0 — RG-B4 区间篇第四批（第 5 章：失败的突破、突破回撤与突破测试）

```yaml
version: 0.18.0
date: 2026-12-06
changes:
  - {id: KU-BRK-RG-009, kind: ADDED}
  - {id: KU-BRK-RG-010, kind: ADDED}
  - {id: KU-FBO-RG-005, kind: ADDED}
  - {id: KU-TRC-RG-005, kind: ADDED}
  - {id: KU-REG-RG-003, kind: ADDED}
  - {id: KU-RSK-RG-002, kind: ADDED}
  - {id: KU-REV-RG-006, kind: ADDED}
  - {id: KU-FBO-RG-006, kind: ADDED}
  - {id: KU-AID-RG-001, kind: ADDED}
  - {id: KU-REV-RG-007, kind: ADDED}
  - {id: KU-REV-RG-008, kind: ADDED}
  - {id: KU-NTC-RG-003, kind: ADDED}
  - {id: R-SET-017, kind: ADDED}
  - {id: R-SET-018, kind: ADDED}
  - {id: S-005, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第四批：第 5 章失败的突破、突破回撤与突破测试；新增突破回撤 Setup S-005
evidence:
  - {kind: SOURCE, ref: "RG PDF 55-70"}
```

## 0.19.0 — RG-B5 区间篇第五批（第 6 章：缺口）

```yaml
version: 0.19.0
date: 2026-12-06
changes:
  - {id: KU-BRK-RG-011, kind: ADDED}
  - {id: KU-EXT-RG-006, kind: ADDED}
  - {id: KU-EXT-RG-007, kind: ADDED}
  - {id: KU-BRK-RG-012, kind: ADDED}
  - {id: KU-REV-RG-009, kind: ADDED}
  - {id: KU-REV-RG-010, kind: ADDED}
  - {id: KU-LIQ-RG-002, kind: ADDED}
  - {id: KU-ENT-RG-006, kind: ADDED}
  - {id: KU-STR-RG-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第五批：第 6 章缺口
evidence:
  - {kind: SOURCE, ref: "RG PDF 71-87"}
```

## 0.20.0 — RG-B6 区间篇第六批（第二部分导论：支撑和阻力；第 7 章：基于尖峰的测量运动）

```yaml
version: 0.20.0
date: 2026-12-06
changes:
  - {id: KU-LIQ-RG-003, kind: ADDED}
  - {id: KU-REV-RG-011, kind: ADDED}
  - {id: KU-REV-RG-012, kind: ADDED}
  - {id: KU-LIQ-RG-004, kind: ADDED}
  - {id: KU-STR-RG-005, kind: ADDED}
  - {id: KU-LIQ-RG-005, kind: ADDED}
  - {id: KU-PSY-RG-005, kind: ADDED}
  - {id: KU-REV-RG-013, kind: ADDED}
  - {id: KU-TRC-RG-006, kind: ADDED}
  - {id: KU-EXT-RG-008, kind: ADDED}
  - {id: KU-EXT-RG-009, kind: ADDED}
  - {id: KU-STR-RG-006, kind: ADDED}
  - {id: KU-ENT-RG-007, kind: ADDED}
  - {id: KU-REG-RG-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第六批：第二部分导论（支撑和阻力）、第 7 章基于尖峰的测量运动
evidence:
  - {kind: SOURCE, ref: "RG PDF 88-107"}
```

## 0.21.0 — RG-B7 区间篇第七批（第 8–10 章：缺口和区间的测量运动、失败反转的信号棒、其他磁力位）

```yaml
version: 0.21.0
date: 2026-12-06
changes:
  - {id: KU-EXT-RG-010, kind: ADDED}
  - {id: KU-EXT-RG-011, kind: ADDED}
  - {id: KU-REV-RG-014, kind: ADDED}
  - {id: KU-LIQ-RG-006, kind: ADDED}
  - {id: KU-PSY-RG-006, kind: ADDED}
  - {id: KU-LIQ-RG-007, kind: ADDED}
  - {id: KU-LIQ-RG-008, kind: ADDED}
  - {id: KU-LIQ-RG-009, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第七批：第 8–10 章缺口和区间的测量运动、失败反转的信号棒、其他磁力位
evidence:
  - {kind: SOURCE, ref: "RG PDF 108-118"}
```

## 0.22.0 — RG-B8 区间篇第八批（第三部分导论：回撤）

```yaml
version: 0.22.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RG-003, kind: ADDED}
  - {id: KU-TRC-RG-007, kind: ADDED}
  - {id: KU-PSY-RG-007, kind: ADDED}
  - {id: KU-REV-RG-015, kind: ADDED}
  - {id: KU-REV-RG-016, kind: ADDED}
  - {id: KU-TRC-RG-008, kind: ADDED}
  - {id: KU-FBO-RG-007, kind: ADDED}
  - {id: KU-ENT-RG-008, kind: ADDED}
  - {id: KU-ENT-RG-009, kind: ADDED}
  - {id: KU-AID-RG-002, kind: ADDED}
  - {id: KU-EXT-RG-012, kind: ADDED}
  - {id: KU-TRC-RG-009, kind: ADDED}
  - {id: KU-ENT-RG-010, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第八批：第三部分导论（回撤：趋势转变为交易区间）
evidence:
  - {kind: SOURCE, ref: "RG PDF 119-136"}
```

## 0.23.0 — RG-B9 区间篇第九批（第 11 章：第一回撤序列；第 12 章：双重顶空头旗形和双重底多头旗形）

```yaml
version: 0.23.0
date: 2026-12-06
changes:
  - {id: KU-TRC-RG-010, kind: ADDED}
  - {id: KU-ENT-RG-011, kind: ADDED}
  - {id: KU-PSY-RG-008, kind: ADDED}
  - {id: KU-RNG-RG-004, kind: ADDED}
  - {id: KU-TRC-RG-011, kind: ADDED}
  - {id: KU-TRC-RG-012, kind: ADDED}
  - {id: KU-FBO-RG-008, kind: ADDED}
  - {id: KU-RSK-RG-003, kind: ADDED}
  - {id: KU-STR-RG-007, kind: ADDED}
  - {id: KU-RNG-RG-005, kind: ADDED}
  - {id: KU-ENT-RG-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第九批：第 11 章第一回撤序列、第 12 章双重顶空头旗形和双重底多头旗形
evidence:
  - {kind: SOURCE, ref: "RG PDF 137-158"}
```

## 0.24.0 — RG-B10 区间篇第十批（第 13 章：20 缺口棒；第 14 章：第一均线缺口棒）

```yaml
version: 0.24.0
date: 2026-12-06
changes:
  - {id: KU-ENT-RG-013, kind: ADDED}
  - {id: KU-REV-RG-017, kind: ADDED}
  - {id: KU-REG-RG-005, kind: ADDED}
  - {id: KU-ENT-RG-014, kind: ADDED}
  - {id: KU-ENT-RG-015, kind: ADDED}
  - {id: R-SET-019, kind: ADDED}
  - {id: R-SET-020, kind: ADDED}
  - {id: S-006, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十批：第 13 章 20 缺口棒、第 14 章第一均线缺口棒；新增 Setup S-006
evidence:
  - {kind: SOURCE, ref: "RG PDF 159-167"}
```

## 0.25.0 — RG-B11 区间篇第十一批（第 15 章：关键转折时间；第 16 章：腿形计数）

```yaml
version: 0.25.0
date: 2026-12-06
changes:
  - {id: KU-REG-RG-006, kind: ADDED}
  - {id: KU-LIQ-RG-010, kind: ADDED}
  - {id: KU-RNG-RG-006, kind: ADDED}
  - {id: KU-STR-RG-008, kind: ADDED}
  - {id: KU-REV-RG-018, kind: ADDED}
  - {id: KU-BRK-RG-013, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十一批：第 15 章关键转折时间、第 16 章腿形计数
evidence:
  - {kind: SOURCE, ref: "RG PDF 168-176"}
```

## 0.26.0 — RG-B12 区间篇第十二批（第 17 章前半：棒线计数，PDF 177–195）

```yaml
version: 0.26.0
date: 2026-12-06
changes:
  - {id: KU-STR-RG-009, kind: ADDED}
  - {id: KU-RNG-RG-007, kind: ADDED}
  - {id: KU-ENT-RG-016, kind: ADDED}
  - {id: KU-FBO-RG-009, kind: ADDED}
  - {id: KU-LIQ-RG-011, kind: ADDED}
  - {id: KU-NTC-RG-004, kind: ADDED}
  - {id: KU-TRC-RG-013, kind: ADDED}
  - {id: KU-EXT-RG-013, kind: ADDED}
  - {id: KU-RSK-RG-004, kind: ADDED}
  - {id: KU-PSY-RG-009, kind: ADDED}
  - {id: KU-REV-RG-020, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十二批：第 17 章前半（棒线计数）；第 17 章仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 177-195"}
```

## 0.27.0 — RG-B13 区间篇第十三批（第 17 章后半：棒线计数，PDF 196–213）

```yaml
version: 0.27.0
date: 2026-12-06
changes:
  - {id: KU-ENT-RG-018, kind: ADDED}
  - {id: KU-PSY-RG-010, kind: ADDED}
  - {id: KU-TRC-RG-014, kind: ADDED}
  - {id: KU-FBO-RG-010, kind: ADDED}
  - {id: KU-ENT-RG-019, kind: ADDED}
  - {id: KU-RNG-RG-008, kind: ADDED}
  - {id: KU-REV-RG-021, kind: ADDED}
  - {id: KU-LIQ-RG-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十三批：第 17 章后半（棒线计数），第 17 章完成
evidence:
  - {kind: SOURCE, ref: "RG PDF 196-213"}
```

## 0.28.0 — RG-B14 区间篇第十四批（第 18 章：楔形和其他三推回撤）

```yaml
version: 0.28.0
date: 2026-12-06
changes:
  - {id: KU-TRC-RG-015, kind: ADDED}
  - {id: KU-STR-RG-010, kind: ADDED}
  - {id: KU-ENT-RG-020, kind: ADDED}
  - {id: KU-FBO-RG-011, kind: ADDED}
  - {id: KU-ENT-RG-021, kind: ADDED}
  - {id: R-SET-021, kind: ADDED}
  - {id: R-SET-022, kind: ADDED}
  - {id: S-007, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十四批：第 18 章楔形和其他三推回撤；新增 Setup S-007 楔形旗形
evidence:
  - {kind: SOURCE, ref: "RG PDF 214-223"}
```

## 0.29.0 — RG-B15 区间篇第十五批（第 19 章：决斗线；第 20 章：双重顶底与头肩形态）

```yaml
version: 0.29.0
date: 2026-12-06
changes:
  - {id: KU-TRC-RG-016, kind: ADDED}
  - {id: KU-REV-RG-022, kind: ADDED}
  - {id: KU-TRC-RG-017, kind: ADDED}
  - {id: KU-BRK-RG-014, kind: ADDED}
  - {id: KU-LIQ-RG-013, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十五批：第 19 章决斗线、第 20 章双重顶底与头肩形态
evidence:
  - {kind: SOURCE, ref: "RG PDF 224-232"}
```

## 0.30.0 — RG-B16 区间篇第十六批（第四部分导论前半：交易区间，PDF 233–249）

```yaml
version: 0.30.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RG-010, kind: ADDED}
  - {id: KU-RNG-RG-011, kind: ADDED}
  - {id: KU-LIQ-RG-014, kind: ADDED}
  - {id: KU-BRK-RG-015, kind: ADDED}
  - {id: KU-PSY-RG-011, kind: ADDED}
  - {id: KU-RNG-RG-012, kind: ADDED}
  - {id: KU-NTC-RG-005, kind: ADDED}
  - {id: KU-RNG-RG-013, kind: ADDED}
  - {id: KU-RSK-RG-005, kind: ADDED}
  - {id: KU-ENT-RG-022, kind: ADDED}
  - {id: KU-PSY-RG-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十六批：第四部分导论前半（交易区间）；第四部分导论仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 233-249"}
```

## 0.31.0 — RG-B17 区间篇第十七批（第四部分导论后半：交易区间，PDF 250–266）

```yaml
version: 0.31.0
date: 2026-12-06
changes:
  - {id: KU-REG-RG-007, kind: ADDED}
  - {id: KU-ENT-RG-023, kind: ADDED}
  - {id: KU-REV-RG-023, kind: ADDED}
  - {id: KU-REV-RG-024, kind: ADDED}
  - {id: KU-FBO-RG-012, kind: ADDED}
  - {id: KU-AID-RG-003, kind: ADDED}
  - {id: KU-TRC-RG-018, kind: ADDED}
  - {id: KU-PSY-RG-013, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十七批：第四部分导论后半（交易区间），第四部分导论完成
evidence:
  - {kind: SOURCE, ref: "RG PDF 250-266"}
```

## 0.32.0 — RG-B18 区间篇第十八批（第 21 章：交易区间交易范例）

```yaml
version: 0.32.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RG-014, kind: ADDED}
  - {id: KU-RSK-RG-006, kind: ADDED}
  - {id: KU-REG-RG-008, kind: ADDED}
  - {id: KU-EXT-RG-014, kind: ADDED}
  - {id: KU-LIQ-RG-015, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十八批：第 21 章交易区间交易范例
evidence:
  - {kind: SOURCE, ref: "RG PDF 267-275"}
```

## 0.33.0 — RG-B19 区间篇第十九批（第 22 章前半：紧凑交易区间，PDF 276–288）

```yaml
version: 0.33.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RG-006, kind: ADDED}
  - {id: KU-EXT-RG-015, kind: ADDED}
  - {id: KU-PSY-RG-014, kind: ADDED}
  - {id: KU-RNG-RG-015, kind: ADDED}
  - {id: KU-STR-RG-011, kind: ADDED}
  - {id: R-CTX-012, kind: ADDED}
  - {id: R-CTX-013, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第十九批：第 22 章前半（紧凑交易区间）；新增规则 R-CTX-012／013；第 22 章仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 276-288"}
```

## 0.34.0 — RG-B20 区间篇第二十批（第 22 章后半：紧凑交易区间范例，PDF 289–301）

```yaml
version: 0.34.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RG-007, kind: ADDED}
  - {id: KU-PSY-RG-015, kind: ADDED}
  - {id: KU-FBO-RG-013, kind: ADDED}
  - {id: KU-TRC-RG-019, kind: ADDED}
  - {id: KU-REV-RG-025, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十批：第 22 章后半（紧凑交易区间范例）；第 22 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RG PDF 289-301"}
```

## 0.35.0 — RG-B21 区间篇第二十一批（第 23 章：三角形；第五部分导论）

```yaml
version: 0.35.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RG-016, kind: ADDED}
  - {id: KU-REV-RG-026, kind: ADDED}
  - {id: KU-FBO-RG-014, kind: ADDED}
  - {id: KU-TRC-RG-020, kind: ADDED}
  - {id: KU-POS-RG-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十一批：第 23 章三角形、第五部分导论
evidence:
  - {kind: SOURCE, ref: "RG PDF 302-307"}
```

## 0.36.0 — RG-B22 区间篇第二十二批（第 24 章：刮头皮，做波段，交易和投资）

```yaml
version: 0.36.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RG-007, kind: ADDED}
  - {id: KU-RSK-RG-008, kind: ADDED}
  - {id: KU-EXT-RG-016, kind: ADDED}
  - {id: KU-EXT-RG-017, kind: ADDED}
  - {id: KU-PSY-RG-016, kind: ADDED}
  - {id: KU-ENT-RG-024, kind: ADDED}
  - {id: KU-FBO-RG-015, kind: ADDED}
  - {id: KU-REG-RG-009, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十二批：第 24 章刮头皮、做波段、交易和投资
evidence:
  - {kind: SOURCE, ref: "RG PDF 308-322"}
```

## 0.37.0 — RG-B23 区间篇第二十三批（第 25 章第一部分：交易者方程，PDF 323–336）

```yaml
version: 0.37.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RG-009, kind: ADDED}
  - {id: KU-RSK-RG-010, kind: ADDED}
  - {id: KU-PSY-RG-017, kind: ADDED}
  - {id: KU-ENT-RG-025, kind: ADDED}
  - {id: KU-PSY-RG-018, kind: ADDED}
  - {id: KU-LIQ-RG-016, kind: ADDED}
  - {id: R-RISK-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十三批：第 25 章第一部分（交易者方程）；新增规则 R-RISK-004；第 25 章仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 323-336"}
```

## 0.38.0 — RG-B24 区间篇第二十四批（第 25 章第二部分：交易者方程的管理，PDF 337–350）

```yaml
version: 0.38.0
date: 2026-12-06
changes:
  - {id: KU-EXT-RG-018, kind: ADDED}
  - {id: KU-PSY-RG-019, kind: ADDED}
  - {id: KU-EXT-RG-019, kind: ADDED}
  - {id: KU-EXT-RG-020, kind: ADDED}
  - {id: KU-RSK-RG-011, kind: ADDED}
  - {id: KU-RSK-RG-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十四批：第 25 章第二部分（交易者方程的管理）；第 25 章仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 337-350"}
```

## 0.39.0 — RG-B25 区间篇第二十五批（第 25 章第三部分：方向概率与失衡，PDF 351–363）

```yaml
version: 0.39.0
date: 2026-12-06
changes:
  - {id: KU-REG-RG-010, kind: ADDED}
  - {id: KU-ENT-RG-026, kind: ADDED}
  - {id: KU-RSK-RG-013, kind: ADDED}
  - {id: KU-EXT-RG-021, kind: ADDED}
  - {id: KU-REG-RG-011, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十五批：第 25 章第三部分（方向概率与失衡）；第 25 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RG PDF 351-363"}
```

## 0.40.0 — RG-B26 区间篇第二十六批（第 26 章：做一笔交易需要两个理由；第 27 章：使用止损单入场）

```yaml
version: 0.40.0
date: 2026-12-06
changes:
  - {id: KU-ENT-RG-027, kind: ADDED}
  - {id: KU-REV-RG-027, kind: ADDED}
  - {id: KU-NTC-RG-008, kind: ADDED}
  - {id: KU-ENT-RG-028, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十六批：第 26 章两个理由、第 27 章止损单入场
evidence:
  - {kind: SOURCE, ref: "RG PDF 364-372"}
```

## 0.41.0 — RG-B27 区间篇第二十七批（第 28 章前半：使用限价单入场，PDF 373–384）

```yaml
version: 0.41.0
date: 2026-12-06
changes:
  - {id: KU-ENT-RG-029, kind: ADDED}
  - {id: KU-FBO-RG-016, kind: ADDED}
  - {id: KU-REV-RG-028, kind: ADDED}
  - {id: KU-TRC-RG-022, kind: ADDED}
  - {id: KU-EXT-RG-022, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十七批：第 28 章前半（限价单入场）；第 28 章仍为部分处理
evidence:
  - {kind: SOURCE, ref: "RG PDF 373-384"}
```

## 0.42.0 — RG-B28 区间篇第二十八批（第 28 章后半：限价单入场范例，PDF 385–395）

```yaml
version: 0.42.0
date: 2026-12-06
changes:
  - {id: KU-REV-RG-029, kind: ADDED}
  - {id: KU-ENT-RG-030, kind: ADDED}
  - {id: KU-TRC-RG-023, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十八批：第 28 章后半（限价单入场范例）；第 28 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RG PDF 385-395"}
```

## 0.43.0 — RG-B29 区间篇第二十九批（第 29 章：保护性止损和跟踪止损）

```yaml
version: 0.43.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RG-014, kind: ADDED}
  - {id: KU-EXT-RG-023, kind: ADDED}
  - {id: KU-EXT-RG-024, kind: ADDED}
  - {id: KU-RSK-RG-015, kind: ADDED}
  - {id: KU-RSK-RG-016, kind: ADDED}
  - {id: KU-EXT-RG-025, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第二十九批：第 29 章保护性止损和跟踪止损
evidence:
  - {kind: SOURCE, ref: "RG PDF 396-411"}
```

## 0.44.0 — RG-B30 区间篇第三十批（第 30 章：获利了结和利润目标）

```yaml
version: 0.44.0
date: 2026-12-06
changes:
  - {id: KU-LIQ-RG-017, kind: ADDED}
  - {id: KU-EXT-RG-026, kind: ADDED}
  - {id: KU-EXT-RG-027, kind: ADDED}
  - {id: KU-RSK-RG-017, kind: ADDED}
  - {id: KU-TRC-RG-024, kind: ADDED}
  - {id: KU-RSK-RG-018, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第三十批：第 30 章获利了结和利润目标
evidence:
  - {kind: SOURCE, ref: "RG PDF 412-417"}
```

## 0.45.0 — RG-B31 区间篇第三十一批（第 31–32 章与作者简介，PDF 418–437；区间篇完成）

```yaml
version: 0.45.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RG-019, kind: ADDED}
  - {id: KU-PSY-RG-020, kind: ADDED}
  - {id: KU-REV-RG-030, kind: ADDED}
  - {id: KU-EXT-RG-028, kind: ADDED}
  - {id: KU-LIQ-RG-018, kind: ADDED}
  - {id: KU-FBO-RG-017, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 区间篇第三十一批：第 31–32 章与作者简介；区间篇全部处理完毕
evidence:
  - {kind: SOURCE, ref: "RG PDF 418-437"}
```

## 0.46.0 — RV-B01 反转篇第一批（第一部分导论前段：趋势反转总论，PDF 4–15）

```yaml
version: 0.46.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-001, kind: ADDED}
  - {id: KU-REV-RV-002, kind: ADDED}
  - {id: KU-STR-RV-001, kind: ADDED}
  - {id: KU-TRC-RV-001, kind: ADDED}
  - {id: KU-PSY-RV-001, kind: ADDED}
  - {id: KU-LIQ-RV-001, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第一批：第一部分导论前段（趋势反转总论）
evidence:
  - {kind: SOURCE, ref: "RV PDF 4-15"}
```

## 0.47.0 — RV-B02 反转篇第二批（第一部分导论中段：反转架构的取舍，PDF 16–26）

```yaml
version: 0.47.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-003, kind: ADDED}
  - {id: KU-REV-RV-004, kind: ADDED}
  - {id: KU-REV-RV-005, kind: ADDED}
  - {id: KU-REV-RV-006, kind: ADDED}
  - {id: KU-EXT-RV-001, kind: ADDED}
  - {id: KU-REV-RV-007, kind: ADDED}
  - {id: KU-EXT-RV-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第二批：第一部分导论中段（反转架构的取舍）
evidence:
  - {kind: SOURCE, ref: "RV PDF 16-26"}
```

## 0.48.0 — RV-B03 反转篇第三批（第一部分导论后段：图例，PDF 27–37；第一部分导论完成）

```yaml
version: 0.48.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-008, kind: ADDED}
  - {id: KU-REV-RV-009, kind: ADDED}
  - {id: KU-STR-RV-002, kind: ADDED}
  - {id: KU-RNG-RV-001, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第三批：第一部分导论后段（图例）；第一部分导论处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 27-37"}
```

## 0.49.0 — RV-B04 反转篇第四批（第 1 章反转交易范例、第 2 章反转强弱的征兆）

```yaml
version: 0.49.0
date: 2026-12-06
changes:
  - {id: KU-PSY-RV-003, kind: ADDED}
  - {id: KU-REV-RV-010, kind: ADDED}
  - {id: KU-REV-RV-011, kind: ADDED}
  - {id: KU-REV-RV-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第四批：第 1 章反转交易范例、第 2 章反转强弱的征兆
evidence:
  - {kind: SOURCE, ref: "RV PDF 38-46"}
```

## 0.50.0 — RV-B05 反转篇第五批（第 3 章前半：重要趋势反转，PDF 47–58）

```yaml
version: 0.50.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-013, kind: ADDED}
  - {id: KU-REV-RV-014, kind: ADDED}
  - {id: KU-REV-RV-015, kind: ADDED}
  - {id: KU-STR-RV-003, kind: ADDED}
  - {id: KU-ENT-RV-002, kind: ADDED}
  - {id: KU-LIQ-RV-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第五批：第 3 章前半（重要趋势反转）
evidence:
  - {kind: SOURCE, ref: "RV PDF 47-58"}
```

## 0.51.0 — RV-B06 反转篇第六批（第 3 章后半：重要趋势反转图例，PDF 59–71；第 3 章完成）

```yaml
version: 0.51.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-016, kind: ADDED}
  - {id: KU-REV-RV-017, kind: ADDED}
  - {id: KU-ENT-RV-003, kind: ADDED}
  - {id: KU-STR-RV-004, kind: ADDED}
  - {id: KU-REV-RV-018, kind: ADDED}
  - {id: KU-ENT-RV-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第六批：第 3 章后半（重要趋势反转图例）；第 3 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 59-71"}
```

## 0.52.0 — RV-B07 反转篇第七批（第 4 章第一部分：高潮反转，PDF 72–83）

```yaml
version: 0.52.0
date: 2026-12-06
changes:
  - {id: KU-STR-RV-005, kind: ADDED}
  - {id: KU-TRC-RV-002, kind: ADDED}
  - {id: KU-REV-RV-019, kind: ADDED}
  - {id: KU-REV-RV-020, kind: ADDED}
  - {id: KU-STR-RV-006, kind: ADDED}
  - {id: KU-LIQ-RV-003, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第七批：第 4 章第一部分（高潮反转）
evidence:
  - {kind: SOURCE, ref: "RV PDF 72-83"}
```

## 0.53.0 — RV-B08 反转篇第八批（第 4 章第二部分：高潮反转图例，PDF 84–95）

```yaml
version: 0.53.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-021, kind: ADDED}
  - {id: KU-RNG-RV-002, kind: ADDED}
  - {id: KU-TRC-RV-003, kind: ADDED}
  - {id: KU-REV-RV-022, kind: ADDED}
  - {id: KU-STR-RV-007, kind: ADDED}
  - {id: KU-PSY-RV-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第八批：第 4 章第二部分（高潮反转图例）
evidence:
  - {kind: SOURCE, ref: "RV PDF 84-95"}
```

## 0.54.0 — RV-B09 反转篇第九批（第 4 章最后部分：高潮反转图例，PDF 96–106；第 4 章完成）

```yaml
version: 0.54.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-023, kind: ADDED}
  - {id: KU-REV-RV-024, kind: ADDED}
  - {id: KU-PSY-RV-005, kind: ADDED}
  - {id: KU-EXT-RV-003, kind: ADDED}
  - {id: KU-STR-RV-008, kind: ADDED}
  - {id: KU-REV-RV-025, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第九批：第 4 章最后部分（高潮反转图例）；第 4 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 96-106"}
```

## 0.55.0 — RV-B10 反转篇第十批（第 5 章前半：楔形和其他三推反转形态，PDF 107–118）

```yaml
version: 0.55.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-026, kind: ADDED}
  - {id: KU-REV-RV-027, kind: ADDED}
  - {id: KU-REV-RV-028, kind: ADDED}
  - {id: KU-FBO-RV-001, kind: ADDED}
  - {id: KU-STR-RV-009, kind: ADDED}
  - {id: KU-RNG-RV-003, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十批：第 5 章前半（楔形和其他三推反转形态）
evidence:
  - {kind: SOURCE, ref: "RV PDF 107-118"}
```

## 0.56.0 — RV-B11 反转篇第十一批（第 5 章后半：楔形图例，PDF 119–129；第 5 章完成）

```yaml
version: 0.56.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-029, kind: ADDED}
  - {id: KU-PSY-RV-006, kind: ADDED}
  - {id: KU-EXT-RV-004, kind: ADDED}
  - {id: KU-STR-RV-010, kind: ADDED}
  - {id: KU-FBO-RV-002, kind: ADDED}
  - {id: KU-ENT-RV-005, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十一批：第 5 章后半（楔形图例）；第 5 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 119-129"}
```

## 0.57.0 — RV-B12 反转篇第十二批（第 6 章：扩张三角形，PDF 130–134；第 6 章完成）

```yaml
version: 0.57.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RV-004, kind: ADDED}
  - {id: KU-EXT-RV-005, kind: ADDED}
  - {id: KU-REV-RV-030, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十二批：第 6 章（扩张三角形）；第 6 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 130-134"}
```

## 0.58.0 — RV-B13 反转篇第十三批（第 7 章前半：最终旗形，PDF 135–146）

```yaml
version: 0.58.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-031, kind: ADDED}
  - {id: KU-REV-RV-032, kind: ADDED}
  - {id: KU-EXT-RV-006, kind: ADDED}
  - {id: KU-FBO-RV-003, kind: ADDED}
  - {id: KU-ENT-RV-006, kind: ADDED}
  - {id: KU-TRC-RV-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十三批：第 7 章前半（最终旗形）
evidence:
  - {kind: SOURCE, ref: "RV PDF 135-146"}
```

## 0.59.0 — RV-B14 反转篇第十四批（第 7 章后半：最终旗形图例，PDF 147–157；第 7 章完成）

```yaml
version: 0.59.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-033, kind: ADDED}
  - {id: KU-TRC-RV-005, kind: ADDED}
  - {id: KU-ENT-RV-007, kind: ADDED}
  - {id: KU-REV-RV-034, kind: ADDED}
  - {id: KU-STR-RV-011, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十四批：第 7 章后半（最终旗形图例）；第 7 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 147-157"}
```

## 0.60.0 — RV-B15 反转篇第十五批（第 8 章：双重顶和双重底回撤，PDF 158–164；第 8 章完成）

```yaml
version: 0.60.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-035, kind: ADDED}
  - {id: KU-STR-RV-012, kind: ADDED}
  - {id: KU-NTC-RV-001, kind: ADDED}
  - {id: KU-RNG-RV-005, kind: ADDED}
  - {id: KU-LIQ-RV-004, kind: ADDED}
  - {id: KU-ENT-RV-008, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十五批：第 8 章（双重顶和双重底回撤）；第 8 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 158-164"}
```

## 0.61.0 — RV-B16 反转篇第十六批（第 9 章前半：失败，PDF 165–177）

```yaml
version: 0.61.0
date: 2026-12-06
changes:
  - {id: KU-FBO-RV-004, kind: ADDED}
  - {id: KU-TRC-RV-006, kind: ADDED}
  - {id: KU-TRC-RV-007, kind: ADDED}
  - {id: KU-FBO-RV-005, kind: ADDED}
  - {id: KU-PSY-RV-007, kind: ADDED}
  - {id: KU-EXT-RV-007, kind: ADDED}
  - {id: KU-EXT-RV-008, kind: ADDED}
  - {id: KU-RNG-RV-006, kind: ADDED}
  - {id: KU-ENT-RV-009, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十六批：第 9 章前半（失败）；第 9 章未完
evidence:
  - {kind: SOURCE, ref: "RV PDF 165-177"}
```

## 0.62.0 — RV-B17 反转篇第十七批（第 9 章后半：失败图例，PDF 178–191；第 9 章完成）

```yaml
version: 0.62.0
date: 2026-12-06
changes:
  - {id: KU-RNG-RV-007, kind: ADDED}
  - {id: KU-POS-RV-001, kind: ADDED}
  - {id: KU-REV-RV-036, kind: ADDED}
  - {id: KU-ENT-RV-010, kind: ADDED}
  - {id: KU-REV-RV-037, kind: ADDED}
  - {id: KU-PSY-RV-008, kind: ADDED}
  - {id: KU-TRC-RV-008, kind: ADDED}
  - {id: KU-LIQ-RV-005, kind: ADDED}
  - {id: KU-STR-RV-013, kind: ADDED}
  - {id: KU-EXT-RV-009, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十七批：第 9 章后半（失败图例）；第 9 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 178-191"}
```

## 0.63.0 — RV-B18 反转篇第十八批（第 10 章：日线图上的巨量反转，PDF 192–194；第二部分导论，PDF 195–196；均完成）

```yaml
version: 0.63.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-038, kind: ADDED}
  - {id: KU-LIQ-RV-006, kind: ADDED}
  - {id: KU-RSK-RV-001, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十八批：第 10 章（日线巨量反转）与第二部分导论；两部分处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 192-196"}
```

## 0.64.0 — RV-B19 反转篇第十九批（第 11 章：一天中的关键时刻，PDF 197–203；第 12 章：市场，PDF 204–205；均完成）

```yaml
version: 0.64.0
date: 2026-12-06
changes:
  - {id: KU-REG-RV-001, kind: ADDED}
  - {id: KU-NTC-RV-002, kind: ADDED}
  - {id: KU-RNG-RV-008, kind: ADDED}
  - {id: KU-TRC-RV-009, kind: ADDED}
  - {id: KU-POS-RV-002, kind: ADDED}
  - {id: KU-NTC-RV-003, kind: ADDED}
  - {id: KU-RSK-RV-002, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第十九批：第 11 章（一天中的关键时刻）与第 12 章（市场）；两章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 197-205"}
```

## 0.65.0 — RV-B20 反转篇第二十批（第 13 章：时间框架和图表类型，PDF 206–216；第 13 章完成）

```yaml
version: 0.65.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RV-003, kind: ADDED}
  - {id: KU-STR-RV-014, kind: ADDED}
  - {id: KU-ENT-RV-011, kind: ADDED}
  - {id: KU-PSY-RV-009, kind: ADDED}
  - {id: KU-POS-RV-003, kind: ADDED}
  - {id: KU-REV-RV-039, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 反转篇第二十批：第 13 章（时间框架和图表类型）；第 13 章处理完毕
evidence:
  - {kind: SOURCE, ref: "RV PDF 206-216"}
```

## 0.66.0 — RV-B21 反转篇第二十一批（第 14 章：全球期货交易系统、盘前、盘后和隔夜市场，PDF 217–221；第 14 章完成）

```yaml
version: 0.66.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RV-004, kind: ADDED}
  - {id: KU-REV-RV-040, kind: ADDED}
  - {id: KU-STR-RV-015, kind: ADDED}
  - {id: KU-EXT-RV-010, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 14 章：全球期货交易系统、盘前、盘后和隔夜市场（PDF 217–221），第 14 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 217-221"}
```

## 0.67.0 — RV-B22 反转篇第二十二批（第 15 章前半：总在场内，PDF 222–231；第 15 章未完成）

```yaml
version: 0.67.0
date: 2026-12-06
changes:
  - {id: KU-AID-RV-001, kind: ADDED}
  - {id: KU-AID-RV-002, kind: ADDED}
  - {id: KU-PSY-RV-010, kind: ADDED}
  - {id: KU-NTC-RV-005, kind: ADDED}
  - {id: KU-RNG-RV-009, kind: ADDED}
  - {id: KU-ENT-RV-012, kind: ADDED}
  - {id: KU-EXT-RV-011, kind: ADDED}
  - {id: KU-POS-RV-004, kind: ADDED}
  - {id: KU-RSK-RV-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 15 章前半：总在场内（PDF 222–231），第 15 章未完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 222-231"}
```

## 0.68.0 — RV-B23 反转篇第二十三批（第 15 章后半：总在场内，PDF 232–241；第 15 章完成）

```yaml
version: 0.68.0
date: 2026-12-06
changes:
  - {id: KU-REG-RV-002, kind: ADDED}
  - {id: KU-TRC-RV-010, kind: ADDED}
  - {id: KU-REV-RV-041, kind: ADDED}
  - {id: KU-PSY-RV-011, kind: ADDED}
  - {id: KU-AID-RV-003, kind: ADDED}
  - {id: KU-EXT-RV-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 15 章后半：总在场内（PDF 232–241），第 15 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 232-241"}
```

## 0.69.0 — RV-B24 反转篇第二十四批（第 16 章：极端刮头皮，PDF 242–253；第 16 章完成）

```yaml
version: 0.69.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RV-005, kind: ADDED}
  - {id: KU-REV-RV-042, kind: ADDED}
  - {id: KU-RNG-RV-010, kind: ADDED}
  - {id: KU-LIQ-RV-007, kind: ADDED}
  - {id: KU-PSY-RV-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 16 章：极端刮头皮（PDF 242–253），第 16 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 242-253"}
```

## 0.70.0 — RV-B25 反转篇第二十五批（第三部分导论前半：第一小时（开盘区间），PDF 254–263；第三部分导论未完成）

```yaml
version: 0.70.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RV-006, kind: ADDED}
  - {id: KU-STR-RV-016, kind: ADDED}
  - {id: KU-RSK-RV-006, kind: ADDED}
  - {id: KU-EXT-RV-013, kind: ADDED}
  - {id: KU-PSY-RV-013, kind: ADDED}
  - {id: KU-LIQ-RV-008, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第三部分导论前半：第一小时（开盘区间）（PDF 254–263），第三部分导论未完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 254-263"}
```

## 0.71.0 — RV-B26 反转篇第二十六批（第三部分导论后半：第一小时（开盘区间），PDF 264–272；第三部分导论完成）

```yaml
version: 0.71.0
date: 2026-12-06
changes:
  - {id: KU-ENT-RV-013, kind: ADDED}
  - {id: KU-STR-RV-017, kind: ADDED}
  - {id: KU-REV-RV-043, kind: ADDED}
  - {id: KU-ENT-RV-014, kind: ADDED}
  - {id: KU-PSY-RV-014, kind: ADDED}
  - {id: KU-NTC-RV-007, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第三部分导论后半：第一小时（开盘区间）（PDF 264–272），第三部分导论完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 264-272"}
```

## 0.72.0 — RV-B27 反转篇第二十七批（第 17 章：与盘前相关的形态；第 18 章：与昨天相关的形态，PDF 273–286；两章完成）

```yaml
version: 0.72.0
date: 2026-12-06
changes:
  - {id: KU-STR-RV-018, kind: ADDED}
  - {id: KU-FBO-RV-006, kind: ADDED}
  - {id: KU-STR-RV-019, kind: ADDED}
  - {id: KU-NTC-RV-008, kind: ADDED}
  - {id: KU-REV-RV-044, kind: ADDED}
  - {id: KU-ENT-RV-015, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 17 章：与盘前相关的形态；第 18 章：与昨天相关的形态（PDF 273–286），两章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 273-286"}
```

## 0.73.0 — RV-B28 反转篇第二十八批（第 19 章前半：开盘形态和反转，PDF 287–294；第 19 章未完成）

```yaml
version: 0.73.0
date: 2026-12-06
changes:
  - {id: KU-RSK-RV-007, kind: ADDED}
  - {id: KU-EXT-RV-014, kind: ADDED}
  - {id: KU-STR-RV-020, kind: ADDED}
  - {id: KU-REV-RV-045, kind: ADDED}
  - {id: KU-AID-RV-004, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 19 章前半：开盘形态和反转（PDF 287–294），第 19 章未完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 287-294"}
```

## 0.74.0 — RV-B29 反转篇第二十九批（第 19 章后半：开盘形态和反转，PDF 295–302；第 19 章完成）

```yaml
version: 0.74.0
date: 2026-12-06
changes:
  - {id: KU-REG-RV-003, kind: ADDED}
  - {id: KU-NTC-RV-009, kind: ADDED}
  - {id: KU-ENT-RV-016, kind: ADDED}
  - {id: KU-TRC-RV-011, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 19 章后半：开盘形态和反转（PDF 295–302），第 19 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 295-302"}
```

## 0.75.0 — RV-B30 反转篇第三十批（第 20 章：缺口开盘；第四部分导论；第 21 章：详细的日内交易示例，PDF 303–316；三部分完成）

```yaml
version: 0.75.0
date: 2026-12-06
changes:
  - {id: KU-REG-RV-004, kind: ADDED}
  - {id: KU-EXT-RV-015, kind: ADDED}
  - {id: KU-PSY-RV-015, kind: ADDED}
  - {id: KU-POS-RV-005, kind: ADDED}
  - {id: KU-REV-RV-046, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 20 章：缺口开盘；第四部分导论；第 21 章：详细的日内交易示例（PDF 303–316），三部分完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 303-316"}
```

## 0.76.0 — RV-B31 反转篇第三十一批（第 22 章：日线图、周线图和月线图，PDF 317–328；第 22 章完成）

```yaml
version: 0.76.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RV-010, kind: ADDED}
  - {id: KU-PSY-RV-016, kind: ADDED}
  - {id: KU-ENT-RV-017, kind: ADDED}
  - {id: KU-LIQ-RV-009, kind: ADDED}
  - {id: KU-PSY-RV-017, kind: ADDED}
  - {id: KU-STR-RV-021, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 22 章：日线图、周线图和月线图（PDF 317–328），第 22 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 317-328"}
```

## 0.77.0 — RV-B32 反转篇第三十二批（第 23 章：期权，PDF 329–350；期权内容不收录，第 23 章完成）

```yaml
version: 0.77.0
date: 2026-12-06
changes:
  - {id: KU-PSY-RV-018, kind: ADDED}
  - {id: KU-RSK-RV-008, kind: ADDED}
  - {id: KU-REV-RV-047, kind: ADDED}
  - {id: KU-RNG-RV-011, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 23 章：期权（PDF 329–350）；期权内容不收录，只收与期权无关的价格行为和纪律内容，第 23 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 329-350"}
```

## 0.78.0 — RV-B33 反转篇第三十三批（第 24 章第一部分：最佳交易，PDF 351–360；第 24 章进行中）

```yaml
version: 0.78.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RV-011, kind: ADDED}
  - {id: KU-ENT-RV-018, kind: ADDED}
  - {id: KU-RSK-RV-009, kind: ADDED}
  - {id: KU-PSY-RV-019, kind: ADDED}
  - {id: KU-RNG-RV-012, kind: ADDED}
  - {id: KU-TRC-RV-012, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章第一部分：最佳交易（PDF 351–360），第 24 章进行中。
evidence:
  - {kind: SOURCE, ref: "RV PDF 351-360"}
```

## 0.79.0 — RV-B34 反转篇第三十四批（第 24 章第二部分：最佳交易，PDF 361–370；第 24 章进行中）

```yaml
version: 0.79.0
date: 2026-12-06
changes:
  - {id: KU-PSY-RV-020, kind: ADDED}
  - {id: KU-EXT-RV-016, kind: ADDED}
  - {id: KU-REV-RV-048, kind: ADDED}
  - {id: KU-TRC-RV-013, kind: ADDED}
  - {id: KU-NTC-RV-012, kind: ADDED}
  - {id: KU-RSK-RV-010, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章第二部分：最佳交易（PDF 361–370），第 24 章进行中。
evidence:
  - {kind: SOURCE, ref: "RV PDF 361-370"}
```

## 0.80.0 — RV-B35 反转篇第三十五批（第 24 章第三部分：最佳交易，PDF 371–380；第 24 章进行中）

```yaml
version: 0.80.0
date: 2026-12-06
changes:
  - {id: KU-EXT-RV-017, kind: ADDED}
  - {id: KU-NTC-RV-013, kind: ADDED}
  - {id: KU-TRC-RV-014, kind: ADDED}
  - {id: KU-PSY-RV-021, kind: ADDED}
  - {id: KU-ENT-RV-019, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章第三部分：最佳交易（PDF 371–380），第 24 章进行中。
evidence:
  - {kind: SOURCE, ref: "RV PDF 371-380"}
```

## 0.81.0 — RV-B36 反转篇第三十六批（第 24 章第四部分：最佳交易，PDF 381–390；第 24 章进行中）

```yaml
version: 0.81.0
date: 2026-12-06
changes:
  - {id: KU-EXT-RV-018, kind: ADDED}
  - {id: KU-NTC-RV-014, kind: ADDED}
  - {id: KU-NTC-RV-015, kind: ADDED}
  - {id: KU-POS-RV-006, kind: ADDED}
  - {id: KU-REV-RV-049, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章第四部分：最佳交易（PDF 381–390），第 24 章进行中。
evidence:
  - {kind: SOURCE, ref: "RV PDF 381-390"}
```

## 0.82.0 — RV-B37 反转篇第三十七批（第 24 章第五部分：最佳交易，PDF 391–400；第 24 章进行中）

```yaml
version: 0.82.0
date: 2026-12-06
changes:
  - {id: KU-EXT-RV-019, kind: ADDED}
  - {id: KU-POS-RV-007, kind: ADDED}
  - {id: KU-REV-RV-050, kind: ADDED}
  - {id: KU-ENT-RV-020, kind: ADDED}
  - {id: KU-LIQ-RV-010, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章第五部分：最佳交易（PDF 391–400），第 24 章进行中。
evidence:
  - {kind: SOURCE, ref: "RV PDF 391-400"}
```

## 0.83.0 — RV-B38 反转篇第三十八批（第 24 章最后部分：最佳交易，PDF 401–409；第 24 章完成）

```yaml
version: 0.83.0
date: 2026-12-06
changes:
  - {id: KU-REV-RV-051, kind: ADDED}
  - {id: KU-RNG-RV-013, kind: ADDED}
  - {id: KU-RSK-RV-011, kind: ADDED}
  - {id: KU-ENT-RV-021, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 24 章最后部分：最佳交易（PDF 401–409），第 24 章完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 401-409"}
```

## 0.84.0 — RV-B39 反转篇第三十九批（第 25 章：交易指引，PDF 410–421；《反转》全书完成）

```yaml
version: 0.84.0
date: 2026-12-06
changes:
  - {id: KU-NTC-RV-016, kind: ADDED}
  - {id: KU-AID-RV-005, kind: ADDED}
  - {id: KU-RSK-RV-012, kind: ADDED}
  - {id: KU-NTC-RV-017, kind: ADDED}
  - {id: KU-PSY-RV-022, kind: ADDED}
  - {id: KU-ENT-RV-022, kind: ADDED}
  - {id: KU-PSY-RV-023, kind: ADDED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 第 25 章：交易指引（PDF 410–421），第 25 章完成，《反转》全书完成。
evidence:
  - {kind: SOURCE, ref: "RV PDF 410-421"}
```

## 0.85.0 — KB-6.4 三本书完整性检查与遗留修正

```yaml
version: 0.85.0
date: 2026-12-07
changes:
  - {id: KU-TRC-RG-013, kind: MODIFIED}
  - {id: KU-REV-RV-003, kind: MODIFIED}
  - {id: KU-POS-RG-002, kind: MODIFIED}
  - {id: KU-REV-RV-017, kind: MODIFIED}
  - {id: KU-RNG-RV-001, kind: MODIFIED}
  - {id: KU-ENT-RV-006, kind: MODIFIED}
  - {id: KU-REV-RV-029, kind: MODIFIED}
  - {id: PROGRESS, kind: STRUCTURAL}
reason: 三本书全部章节为 PROCESSED；按原书 P 标记改正 5 处原书页码；2 处可量化门槛补登为待回测参数；写明台账 batch 字段的区间写法。
evidence:
  - {kind: SOURCE, ref: "RV PDF 17, 36, 68, 125-127, 140-144；RG PDF 178, 305-309"}
  - {kind: STRUCTURAL, ref: "PROGRESS.yaml 头部注释"}
```

## 0.86.0 — KB-7.2 冲突矩阵与规则候选

```yaml
version: 0.86.0
date: 2026-12-07
changes:
  - {id: R-RISK-005, kind: ADDED}
  - {id: R-RISK-006, kind: ADDED}
  - {id: R-CTX-014, kind: ADDED}
  - {id: R-CTX-015, kind: ADDED}
  - {id: R-CTX-016, kind: ADDED}
  - {id: R-CTX-017, kind: ADDED}
  - {id: R-EXE-003, kind: ADDED}
  - {id: R-EXE-004, kind: ADDED}
  - {id: R-EXE-005, kind: ADDED}
  - {id: R-EXE-001, kind: MODIFIED}
reason: 7.2：把蒸馏中积累的规则候选写成规则（止损后再入场、上月亏损不做反转、均线一侧占优、紧凑区间、中段区间中部、止损改远、越过止损仍持仓、逆势单在顺势二次信号离场）；R-EXE-001 不再把逆势单的离场当作提前离场（C-007）。
evidence:
  - {kind: SOURCE, ref: "出处取自所引知识单元：KU-PSY-RV-016、KU-NTC-RV-016、KU-NTC-RG-005、KU-NTC-RG-006、KU-NTC-RV-014、KU-RSK-RG-007、KU-RSK-RG-014、KU-REV-RG-015、KU-EXT-RG-013、KU-POS-RV-005"}
  - {kind: STRUCTURAL, ref: "CONFLICT_MATRIX.md C-007"}
```

## 0.86.1 — 冲突矩阵 C-010 用户决定

```yaml
version: 0.86.1
date: 2026-12-07
changes:
  - {id: CONFLICT_MATRIX, kind: STRUCTURAL}
reason: 用户决定保留 1m 精细入场周期；C-010 改为 USER_DECIDED，并写明边界：信号和反转只认 5 分钟图，1m 只在已成立的 5 分钟架构里细化入场时机，不产生入场理由、不改止损。
evidence:
  - {kind: STRUCTURAL, ref: "CONFLICT_MATRIX.md C-010"}
```

## 0.87.0 — KB-7.3 系统提示词、执行流程和 8 个 Skill

```yaml
version: 0.87.0
date: 2026-12-07
changes:
  - {id: MASTER_SYSTEM_PROMPT, kind: STRUCTURAL}
  - {id: EXECUTION_WORKFLOW, kind: STRUCTURAL}
  - {id: SKILLS, kind: STRUCTURAL}
reason: 三本书蒸馏完成后补全提示词、执行流程和 8 个 Skill 的规则依赖、执行步骤、失败模式与测试用例；discipline-guard 的规则映射到已有纪律事件和 watch 规则名；写入 C-001（15／60 分钟只作说明）和 C-010（1m 只细化入场时机）的边界。
evidence:
  - {kind: STRUCTURAL, ref: "DECISION_RULES.yaml、SETUPS.yaml、TEST_CASES.jsonl、CONFLICT_MATRIX.md、MENTAL_MODELS.md"}
```

## 0.88.0 — KB-7.4 验证报告

```yaml
version: 0.88.0
date: 2026-12-07
changes:
  - {id: VALIDATION_REPORT, kind: STRUCTURAL}
reason: 汇总规则和 Setup 的五维验证状态、阈值来源和测试覆盖；实际有效性全部 UNVALIDATED，回测全部 NOT_RUN；列出值得另开 change 回放的候选 Setup 顺序。
evidence:
  - {kind: STRUCTURAL, ref: "DECISION_RULES.yaml、SETUPS.yaml、TEST_CASES.jsonl、KNOWLEDGE_BASE.jsonl"}
```
