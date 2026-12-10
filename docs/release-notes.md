<!--
发布说明的写法（每次发版前改写本文件，发布流程把它原样作为 Release 描述）：
- 面向使用者：新增、变更、修复、下载、已知问题；中文在前，英文在后。
- 不写内部过程：协作工具和对话、PR 或分支编号、测试细节、内部文档名。
- 历史版本的说明留在 docs/release-notes/ 里，每个版本一个文件。
-->
开源的法律数据包，供 [LexOrder（律迹）](https://github.com/zaenzhang/LexOrder) 和其他工具使用。在律迹里到 **设置 → 法规库** 即可安装或更新，不需要手动下载。

## 新增

- **编章目录**：司法解释等文件的分部标题（如“一、管辖”和其下的“（一）不动产抵押”）现在和法律的编、章、节一样记在条文的 `chapter` 里，阅读时可以按部分浏览。全国性法规库有 82 件、5,410 条新增了编章，包括民诉法解释、民事诉讼证据规定、民法典合同编通则解释、担保制度解释、总则编解释、婚姻家庭编解释（一）、继承编解释（一）、民法典时间效力规定和行政诉讼法解释。随律迹安装的精选法规 75 件中，46 件带编章目录；劳动法 1994 年版、仲裁法 1994 年和 2009 年版、劳动合同法 2007 年版、行政诉讼法 2014 年版的章节取自章节未变的后一版本，依据写在 `headingsSource` 里。
- **失效日期**：每个法规版本可以有 `effectiveTo`（失效日期，不含当日）、`effectiveToBasis`（来由：来源写明、律迹整理、废止记录、下一版本的施行日）和 `repealedBy`（废止依据）。本版有 7,723 个版本有了失效日期，其中包括《民法典》第一千二百六十条自 2021 年 1 月 1 日起废止的婚姻法、继承法、民法通则、收养法、担保法、合同法、物权法、侵权责任法、民法总则。法规数据包的 `statutes` 表在末尾增加 `effective_to_basis`、`repealed_by` 两列。
- **只提示真正的更新**：`catalog.json` 为每个数据包增加内容摘要 `contentSha256` 和内容最后一次变化所在的版本 `updatedIn`，顶层增加本版发布说明的地址 `notesUrl`。以后内容没变的包不再提示更新。本版是第一份带内容摘要的目录，所有数据包都会提示更新一次。
- **质量报告**：每个版本附 `quality.json`，列出缺少时效、只有公布日期、施行区间冲突、已修改或已废止但没有失效日期等指标，按全国性文件和地方性法规分开。

## 变更

- **施行日期**：汇编文本沿用原法施行日的 133 个版本改记为公布日期，原值保留在 `originalEffectiveFrom`（例如刑法 1998–2017 年间的各修正文本原来都记为 1997 年 10 月 1 日）。仍早于公布日期、又没有收录更早文本的法律、行政法规和地方性法规版本，依据记为 `inherited`：这是某日公布的文本，更早的文本可能不同。
- 精选法规写明的日期优先于其他来源：例如刑法 2023 年修正文本的施行日期为 2024 年 3 月 1 日（刑法修正案（十二）），企业破产法（试行）为 1988 年 11 月 1 日。
- 字段说明见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)。新增的都是字段和列，原有字段的含义不变。

## 修复

- 455 条条文末尾混进的分部标题（如“二、回避”）和 73 个文件前言末尾的标题已移出正文，改为编章。法规件数和条文数不变。

## 下载

- 目录文件：<https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>，列出每个数据包的地址、大小、SHA-256、内容摘要和最后更新版本。
- 数据包和 `quality.json` 见下方附件，校验值见 `SHA256SUMS`。
- 字段说明见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)，数据来源见 [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md)。

## 已知问题

- 没有后续版本、来源也没写废止日的已废止文件，还没有失效日期；没有失效日期不代表仍然有效。
- 由同一天的修改决定另定施行日期的版本，施行日期暂记为公布日期。例如刑法修正案（九）修正后的文本记为 2015 年 8 月 29 日，实际自 2015 年 11 月 1 日起施行。
- 公司法 1993、1999、2004、2005 年版和行政诉讼法 1989 年版暂无编章目录。
- 数据仅供学习和研究使用，不构成法律意见。

---

# v2026.12.12

Open legal data packs for [LexOrder](https://github.com/zaenzhang/LexOrder) and other tools. In LexOrder, install or update them under **Settings → 法规库** (statute library); no manual download is needed.

## New

- **Tables of contents**: part headings of judicial interpretations and similar documents (such as "一、管辖" and, below it, "（一）不动产抵押") are now recorded in each article's `chapter`, like the parts, chapters and sections of a law, so these documents can be browsed by part. 82 documents with 5,410 articles in the national library gain headings, among them the interpretations of the Civil Procedure Law and the Administrative Litigation Law, the provisions on evidence in civil procedure, and the Civil Code interpretations on contracts (general part), security interests, the general part, marriage and family (I), succession (I) and temporal application. Of the 75 curated statutes installed with LexOrder, 46 now have a table of contents. For the Labour Law of 1994, the Arbitration Law of 1994 and 2009, the Labour Contract Law of 2007 and the Administrative Litigation Law of 2014, the chapters were taken from the next version, whose amendment left the chapters unchanged; `headingsSource` states the basis.
- **End dates**: each statute version can carry `effectiveTo` (the first day it no longer applies), `effectiveToBasis` (stated by the source, curated by LexOrder, a recorded repeal, or the commencement of the next version) and `repealedBy` (the repealing provision). 7,723 versions now have an end date, including the nine laws repealed by Article 1260 of the Civil Code from 1 January 2021 (Marriage Law, Succession Law, General Principles of the Civil Law, Adoption Law, Security Law, Contract Law, Property Law, Tort Liability Law and General Provisions of the Civil Law). The `statutes` table of the statute packs gains two columns at the end, `effective_to_basis` and `repealed_by`.
- **Updates only when content changes**: `catalog.json` gives every pack a content digest `contentSha256` and `updatedIn`, the release in which its content last changed, plus `notesUrl`, the address of the release notes. From now on, packs whose content did not change are no longer offered as updates. This is the first catalog with content digests, so every pack is offered as an update once.
- **Quality report**: each release has a `quality.json` with counts of versions lacking a validity status, with only a publication date, with overlapping validity intervals, or marked amended or repealed without an end date, for national and local legislation separately.

## Changes

- **Commencement dates**: 133 consolidated texts that repeated the original act's commencement date now carry their publication date instead, with the old value kept in `originalEffectiveFrom` (for example, the amended texts of the Criminal Law from 1998 to 2017 all used to say 1 October 1997). Versions of laws, administrative regulations and local regulations that still take effect before their publication, and whose earlier texts are not in the data, are marked `inherited`: the text is the one published on that day, and earlier texts may differ.
- Dates given in the curated statutes take precedence over other sources: the 2023 text of the Criminal Law applies from 1 March 2024 (Amendment XII), and the Enterprise Bankruptcy Law (for Trial Implementation) from 1 November 1988.
- Fields are described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md). Only fields and columns were added; existing fields keep their meaning.

## Fixes

- Part headings that had slipped into the end of 455 articles (such as "二、回避") and into the end of the preamble of 73 documents were moved out of the text and into the headings. The number of statutes and articles is unchanged.

## Download

- Catalog: <https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>, listing each pack's URL, size, SHA-256, content digest and the release in which it last changed.
- Packs and `quality.json` are attached below; checksums are in `SHA256SUMS`.
- Fields are described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md) and sources in [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md) (both in Chinese).

## Known issues

- Repealed documents that have no later version and no repeal date in the source still have no end date; a missing end date does not mean a version is in force.
- Where an amending decision set a commencement date later than its publication, the amended text still carries the publication date: the text amended by Criminal Law Amendment IX says 29 August 2015, but it applied from 1 November 2015.
- The Company Law of 1993, 1999, 2004 and 2005 and the Administrative Litigation Law of 1989 have no table of contents yet.
- The data is for study and research and is not legal advice.
