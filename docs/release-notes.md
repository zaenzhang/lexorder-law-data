<!--
发布说明的写法（每次发版前改写本文件，发布流程把它原样作为 Release 描述）：
- 面向使用者：新增、变更、修复、下载、已知问题；中文在前，英文在后。
- 不写内部过程：协作工具和对话、PR 或分支编号、测试细节、内部文档名。
- 历史版本的说明留在 docs/release-notes/ 里，每个版本一个文件。
-->
开源的法律数据包，供 [LexOrder（律迹）](https://github.com/zaenzhang/LexOrder) 和其他工具使用。在律迹里到 **设置 → 法规库** 即可安装或更新，不需要手动下载。

## 新增

- **研究笔记资料**：办案资料包新增 `research-wiki/` 目录，供律迹的“研究笔记”按法域使用。中国内地首批包括 18 个法律领域的叫法、2 篇检索方法（类案检索怎么做、法条时效与新旧法衔接）和 1 个笔记模板（类案检索报告）。方法页和模板标记为草稿，引用的条文已与官方文本核对。格式见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)。

## 变更

- 法规、案例、参考表和其他办案资料的内容与 2026.12.10 相同。

## 下载

- 目录文件：<https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>，列出每个数据包的地址、大小和 SHA-256。
- 数据包见下方附件，校验值见 `SHA256SUMS`。
- 字段说明见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)，数据来源见 [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md)。

## 已知问题

- 部分法规版本缺少效力状态或失效日期，使用时请以官方公布文本为准。
- 数据仅供学习和研究使用，不构成法律意见。

---

# v2026.12.11

Open legal data packs for [LexOrder](https://github.com/zaenzhang/LexOrder) and other tools. In LexOrder, install or update them under **Settings → 法规库** (statute library); no manual download is needed.

## New

- **Research notes material**: the practice pack gains a `research-wiki/` folder that LexOrder's research notes read per jurisdiction. Mainland China starts with names for 18 areas of law, 2 research method pages (searching similar cases; temporal application of old and new law) and 1 note template (similar-case search report). The method pages and template are marked as drafts; the provisions they quote were checked against the official texts. The format is described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md).

## Changes

- Statutes, cases, reference tables and the rest of the practice data are unchanged from 2026.12.10.

## Download

- Catalog: <https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>, listing each pack's URL, size and SHA-256.
- Packs are attached below; checksums are in `SHA256SUMS`.
- Fields are described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md) and sources in [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md) (both in Chinese).

## Known issues

- Some statute versions lack a validity status or an end date; rely on the officially published text.
- The data is for study and research and is not legal advice.
