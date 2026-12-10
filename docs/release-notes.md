<!--
发布说明的写法（每次发版前改写本文件，发布流程把它原样作为 Release 描述）：
- 面向使用者：新增、变更、修复、下载、已知问题；中文在前，英文在后。
- 不写内部过程：协作工具和对话、PR 或分支编号、测试细节、内部文档名。
- 历史版本的说明留在 docs/release-notes/ 里，每个版本一个文件。
-->
开源的法律数据包，供 [LexOrder（律迹）](https://github.com/zaenzhang/LexOrder) 和其他工具使用。在律迹里到 **设置 → 法规库** 即可安装或更新，不需要手动下载。

## 新增

- **中国内地办案资料包** `practice-cn-mainland.tar.gz`：法域档案、精选法规 75 件、期限规则 60 条、2025–2027 年节假日、文书模板 61 个和版式、审查清单、法院名录、仲裁机构、案由、行政区划。源文件在 `jurisdictions/cn-mainland/`。
- `catalog.json` 新增 `practice` 列表，每个数据包增加 `jurisdiction` 字段，便于按法域选用。

## 变更

- 案由、法院、仲裁机构三张表从参考表包移到办案资料包，参考表包现为 6 张表。
- 法规（32,213 件）和案例（7,098 篇）的内容与 2026.12.09 相同。

## 下载

- 目录文件：<https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>，列出每个数据包的地址、大小和 SHA-256。
- 数据包见下方附件，校验值见 `SHA256SUMS`。
- 字段说明见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)，数据来源见 [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md)。

## 已知问题

- 部分法规版本缺少效力状态或失效日期，使用时请以官方公布文本为准。
- 数据仅供学习和研究使用，不构成法律意见。

---

# v2026.12.10

Open legal data packs for [LexOrder](https://github.com/zaenzhang/LexOrder) and other tools. In LexOrder, install or update them under **Settings → 法规库** (statute library); no manual download is needed.

## New

- **Mainland China practice pack** `practice-cn-mainland.tar.gz`: the jurisdiction profile, 75 selected statutes, 60 deadline rules, public holidays for 2025–2027, 61 document templates with layouts, review checklists, court and arbitration institution directories, causes of action and administrative regions. Sources live in `jurisdictions/cn-mainland/`.
- `catalog.json` gains a `practice` list, and every pack carries a `jurisdiction` field.

## Changes

- The causes of action, courts and arbitration institutions tables moved from the reference pack to the practice pack; the reference pack now holds 6 tables.
- Statutes (32,213) and cases (7,098) are unchanged from 2026.12.09.

## Download

- Catalog: <https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>, listing each pack's URL, size and SHA-256.
- Packs are attached below; checksums are in `SHA256SUMS`.
- Fields are described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md) and sources in [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md) (both in Chinese).

## Known issues

- Some statute versions lack a validity status or an end date; rely on the officially published text.
- The data is for study and research and is not legal advice.
