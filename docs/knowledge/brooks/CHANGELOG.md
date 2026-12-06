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
