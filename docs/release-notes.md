<!--
发布说明的写法（每次发版前改写本文件，发布流程把它原样作为 Release 描述）：
- 面向使用者：新增、变更、修复、下载、已知问题；中文在前，英文在后。
- 不写内部过程：协作工具和对话、PR 或分支编号、测试细节、内部文档名。
- 历史版本的说明留在 docs/release-notes/ 里，每个版本一个文件。
-->
开源的法律数据包，供 [LexOrder（律迹）](https://github.com/zaenzhang/LexOrder) 和其他工具使用。在律迹里到 **设置 → 法规库** 即可安装或更新，不需要手动下载。

## 新增

- **更全的法规库**：法律法规从 32,213 件增加到 **45,502 件**，条文从 119 万条增加到 1,615,085 条。主来源换成中文法律文献共建库 [cn-law-files](https://github.com/lean-cn-law/cn-law-files)。
- **地方政府规章**：新增 7,827 件，和地方性法规放在同一个省份数据包里。
- **规范性文件**：新增 1,158 件，包括国务院办公厅、最高人民法院、国家税务总局、财政部等机关的文件。
- **历史版本**：补上民事诉讼法 1991、2007、2012 年版等以前没有的版本。
- **编章目录**：公司法 1999、2004 年版和行政诉讼法 1989 年版有了编章目录。
- **废止日期**：约 2,000 件已废止的法规有了失效日期和废止依据，例如《失业保险条例》第三十三条废止《国有企业职工待业保险规定》。依据取自新法规里的“同时废止”条款和人大、政府的废止决定。
- **更细的分类**：地方文件标出制定的市、州、县（1.8 万余件）；自治条例和经济特区法规单独归类。

## 变更

- 正文更干净：去掉了页码、多余编号和格式残留，引号和括号恢复为全角。
- 编章标题去掉了“总　则”这类字间空格。
- 已被新版本取代或已废止、但来源仍标“有效”或没有标注的版本，时效改为“已修改”或“已废止”。
- 标题里汇编者加的“（失效）”“（已记录）”等标注已去掉，“失效”改记在时效里。
- 部分规章的公布日期原来误记为施行日期，现按发布机关的公布日期更正。
- 新增三个可选字段：`city`（制定机关所在的市、州、县）、`verification`（正文是否取自发布机关网页并经机器校验）和 `textFrom`（正文改用另一来源时的出处）。国家法律法规数据库收录的文件编号不变；部分部门规章换了编号。

## 下载

- 目录文件：<https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>，列出每个数据包的地址、大小、SHA-256、内容摘要和最后更新版本。
- 数据包和 `quality.json` 见下方附件，校验值见 `SHA256SUMS`。
- 字段说明见 [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md)，数据来源见 [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md)。

## 已知问题

- 多数地方性法规的正文从 Word 原件提取，尚未逐件对照发布机关原文；引用前请打开官方链接核对。
- 15,068 件没有时效标注，其中一半以上是地方政府规章。没有标注不代表有效。
- 没有后续版本，来源和其他法规也没写明废止日的已废止文件，还没有失效日期。
- 公司法 1993、2005 年版暂无编章目录。
- 数据仅供学习和研究使用，不构成法律意见。

---

# v2026.12.29

Open legal data packs for [LexOrder](https://github.com/zaenzhang/LexOrder) and other tools. In LexOrder, install or update them under **Settings → 法规库** (statute library); no manual download is needed.

## New

- **A larger statute library**: 45,502 documents (previously 32,213) with 1,615,085 articles (previously 1.19 million). The primary source is now [cn-law-files](https://github.com/lean-cn-law/cn-law-files), a community collection of Chinese legal texts.
- **Local government rules**: 7,827 documents, in the same provincial packs as local regulations.
- **Normative documents**: 1,158 documents issued by the General Office of the State Council, the Supreme People's Court, the State Taxation Administration, the Ministry of Finance and others.
- **Earlier versions** that were missing, such as the Civil Procedure Law of 1991, 2007 and 2012.
- **Tables of contents** for the Company Law of 1999 and 2004 and the Administrative Litigation Law of 1989.
- **Repeal dates**: about 2,000 repealed documents now have an end date and the provision that repealed them, read from the "repealed at the same time" clauses of newer documents and from repeal decisions.
- **Finer sorting**: local documents name the city, prefecture or county that made them (over 18,000), and autonomous regulations and special economic zone regulations are separate kinds.

## Changes

- Cleaner text: page numbers, stray list numbers and leftover markup are gone, and quotation marks and brackets are full-width again.
- Headings no longer contain spacing between characters ("总　则").
- Versions that were replaced or repealed but still marked in force, or not marked at all, are now marked amended or repealed.
- Marks added by compilers, such as "（失效）", are gone from titles; the validity status records them instead.
- Some rules carried their commencement date as publication date; they now carry the date of publication.
- Three optional fields: `city` (the city, prefecture or county that made a local document), `verification` (whether the text was taken from the issuing body's website and checked by machine) and `textFrom` (where the text comes from when another source's copy is used). Documents from the national database keep their ids; some department rules have new ones.

## Download

- Catalog: <https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json>, listing each pack's URL, size, SHA-256, content digest and the release in which it last changed.
- Packs and `quality.json` are attached below; checksums are in `SHA256SUMS`.
- Fields are described in [docs/schema.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/schema.md) and sources in [docs/sources.md](https://github.com/zaenzhang/lexorder-law-data/blob/main/docs/sources.md) (both in Chinese).

## Known issues

- The text of most local regulations was extracted from Word files and has not been compared with the issuing body's text one by one; check the official link before citing.
- 15,068 documents have no validity status, more than half of them local government rules. No status does not mean in force.
- Repealed documents that have no later version, and whose repeal date is stated neither in the source nor in another document, still have no end date.
- The Company Law of 1993 and 2005 has no table of contents yet.
- The data is for study and research and is not legal advice.
