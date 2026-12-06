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
