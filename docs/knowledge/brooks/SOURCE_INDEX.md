# 来源索引

机器可读的登记在 `SOURCES.yaml`，本文件给人看。原书文件在 `books_root` 下，不进仓库。

| 书码 | 书名 | 作者 | 版本／ISBN | 页码体系 | sha256 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| `TR` | Trading Price Action Trends | Al Brooks | 待填 | 待填 | 待填 | `NOT_REGISTERED` |
| `RG` | Trading Price Action Trading Ranges | Al Brooks | 待填 | 待填 | 待填 | `NOT_REGISTERED` |
| `RV` | Trading Price Action Reversals | Al Brooks | 待填 | 待填 | 待填 | `NOT_REGISTERED` |

## 登记步骤

1. 把文件放进 `books_root`（默认 `~/trading-agent-data/books/`）。
2. 在 `SOURCES.yaml` 填 `file`（相对 `books_root` 的路径）、`sha256`、`locator_kind`（`page` 印刷页码、`location` 电子版位置、`section` 章节编号）、版本和 ISBN，`status` 改为 `REGISTERED`，同步本表。
3. 在 `PROGRESS.yaml` 按实物目录列出全部章节，状态 `UNPROCESSED`。
4. 运行 `knowledge validate --check-sources`。
