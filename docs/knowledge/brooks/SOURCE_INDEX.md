# 来源索引

机器可读的登记在 `SOURCES.yaml`，本文件给人看。原书文件在 `books_root` 下，不进仓库。

| 书码 | 书名 | 作者 | 版本 | 页码体系 | sha256 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| `TR` | 《价格行为交易之趋势篇》（Trading Price Action Trends） | Al Brooks 著，罗光海 译 | 中文社区译本 PDF，修订版，2013-10，407 页 | PDF 物理页；另记英文原书页码 | `139a727c…c26ad13d` | `REGISTERED` |
| `RG` | 《价格行为交易之区间篇》（Trading Price Action Trading Ranges） | Al Brooks 著，译者未署名 | 中文社区译本 PDF，最新版，约 2014，437 页 | 同上 | `207b2df8…9ae72e29` | `REGISTERED` |
| `RV` | 《价格行为交易之反转篇》（Trading Price Action Reversals） | Al Brooks 著，译者未署名 | 中文社区译本 PDF，最新版，2014，421 页 | 同上（页脚页码比 PDF 页小 1） | `a4a56971…7b190c3c8` | `REGISTERED` |

## 关于这三份文件

- 都是**社区翻译**（新标志论坛／正觉之光交易学堂），不是 Wiley 官方中文版。知识条目的"原书引用"实际是这份译文；译名和英文原书不一致时，以英文原书页码对照为准。
- 译文保留了英文原书页码（正文里的 `P165`、`198 TREND LINES AND CHANNELS` 一类标记）。出处同时记 PDF 物理页（`locator.value`）和英文原书页码（`orig_page`），可以拿英文原版核对。
- 文字层完整，用 pypdf 抽取，没有 OCR。空白页 5 页（TR 9、27、308；RG 44、232）。
- 图表是图像，没有逐张识别；只用正文对图表的讲解。每章含图的页数记在 `PROGRESS.yaml` 的 `unparseable_items`。
- 译者用红色标出的存疑术语，抽取后看不出颜色。

## 登记步骤

1. 把文件放进 `books_root`（默认 `~/trading-agent-data/books/`）。
2. 在 `SOURCES.yaml` 填 `file`（相对 `books_root` 的路径）、`sha256`、`locator_kind`（`page` 印刷页码、`location` 电子版位置、`section` 章节编号）、版本和 ISBN，`status` 改为 `REGISTERED`，同步本表。
3. 在 `PROGRESS.yaml` 按实物目录列出全部章节，状态 `UNPROCESSED`。
4. 运行 `knowledge validate --check-sources`。
