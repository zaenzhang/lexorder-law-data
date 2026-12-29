# 数据结构

约定：字段只增加，不改变已有字段的含义。不兼容的改动提高 `schemaVersion`。

## catalog.json

```
{ schemaVersion, version, jurisdiction,
  notesUrl,               // 本版本的发布说明：https://github.com/zaenzhang/lexorder-law-data/releases/tag/v<version>
  summary, sources[], packs[], practice[] }
packs[]: { id, kind: statutes|cases|reference, jurisdiction, title,
           version,               // 发布版本，每次发版都换成发版日期
           updatedIn,             // 内容最后一次变化所在的版本，不晚于 version
           schemaVersion, file, url,
           size, sha256,          // 压缩后文件
           rawSize, rawSha256,    // 解压后文件
           contentSha256,         // 逻辑内容摘要，见下
           counts, region?, regionCode? }
practice[]: 字段同 packs[]，kind 固定为 practice，每个法域一项
```

办案资料包单独列在 `practice` 里：早于它发布的客户端不认识 `practice` 这种包，放进 `packs` 会让它们读不了整个目录。

客户端判断“有没有更新”用 `updatedIn`（没有这个字段的旧目录用 `version`）和已安装的版本比较，只有内容真正变了的包才提示更新。版本号补零（`2026.12.09`、同日修正版 `2026.12.09.1`），按文本比较即是先后顺序。

`contentSha256` 只看内容，与 SQLite 和 gzip 的实现、发布版本无关，本地和 CI 构建结果相同：

- SQLite 包：`sqlite_master` 里的表结构、包的 `schemaVersion`，以及每张表按主键顺序读出的全部行，逐行写成规范 JSON（键排序、无空白、UTF-8）后求 SHA-256。不计 `meta` 里的 `version` 和 `pack`，`source_url` 里 `…/blob/<提交号>/…` 的提交号用 `-` 代替。
- tar 包：按路径排序的每个文件（路径加内容）。`pack.json` 去掉 `version`，参考表去掉 `source.commit`，两者按规范 JSON 计算。

`updatedIn` 的算法：取早于本版本的最新一个 `v*` tag，读它的 `catalog.json`（`git show <tag>:catalog.json`）。同 `id` 的包 `contentSha256` 相同时沿用它的 `updatedIn`（没有就用它的 `version`），不同或没有时记本版本。取不到上一个 tag 时构建失败并提示 `git fetch --tags`，只有第一次发版可以用 `--first-release` 跳过。2026.12.12 之前的目录没有 `contentSha256`，所以第一次用这种格式发布时所有包都记为更新一次。发版的 CI 构建用 `--verify-catalog catalog.json`：每个包的 `contentSha256` 必须与仓库里提交的 `catalog.json` 一致，`updatedIn` 取仓库里的值。

## 法规包（statutes-*.sqlite）

```sql
meta(key, value)        -- kind, pack, version, schemaVersion, jurisdiction
statutes(
  id primary key,       -- flk-<国家法律法规数据库编号> | cnlaw-… | chinalaws-… | lawrefbook-… | lawsdata-… | lexorder-…
  title, short_name,
  name_key,             -- 去掉“中华人民共和国”、空白和书名号后的名称，用来按名称查
  level,                -- 法律 | 法律解释 | 行政法规 | 监察法规 | 司法解释 | 司法文件 | 部门规章 | 规范性文件 | 地方性法规 | 地方政府规章
  branch,               -- 法律部门，仅 level=法律：宪法、宪法相关法、民法商法、行政法、经济法、社会法、刑法、诉讼与非诉讼程序法……
  issuer,               -- 制定机关，仅部门规章
  region, region_code,  -- 省级地区和两位代码，仅地方文件（地方性法规、地方政府规章、地方规范性文件）
  office,               -- 来源记载的制定或发布机关
  doc_type,             -- 来源的原始分类（如“修改、废止的决定”）；地方性法规里的自治条例、经济特区法规由标题识别，单独标出
  doc_number,           -- 文号
  published_on,         -- 公布日期
  effective_from,       -- 施行日期
  effective_from_basis, -- stated（写明）| publication（来源没写，暂记为公布日期；或汇编文本沿用了原法施行日，已改记为公布日期）
                        -- | inherited（版本链的第一版仍早于公布日期：沿用了没有收录的更早文本的施行日，此为某日公布的文本，更早的文本可能不同）
  effective_to,         -- 失效日期，不含当日：这一天起本版本不再适用；按法域当地日期；NULL 表示没有已知的失效日期
  validity,             -- 有效 | 已修改 | 已废止 | 尚未生效 | NULL（来源未标注）；已过失效日期而来源没标或仍标有效的，被后一版本取代记为已修改，被废止记为已废止
  structure,            -- articles | unnumbered
  official_url, source_id, source_url, status, article_count,
  extra,                -- JSON：preamble（条文之前的文字）、appendix（条文之后的附件）、
                        -- originalEffectiveFrom（被改记前来源写的施行日期）、headingsSource（编章标题取自哪个版本，见下）、
                        -- verification（official 正文取自发布机关网页并经机器校验 | unverified 待核验，仅 cn-law-files）、
                        -- city（地方文件的制定机关所在的市、州、盟、县，由机关名称得出；省级文件没有）、
                        -- textFrom（正文改用另一来源的同版文本时，那份文本的地址）等
  effective_to_basis,   -- source（来源写明的废止日）| curated（律迹整理的日期）| repeal（extra/repeals.json，或其他文件里的废止条款，见 scripts/repeals.py）| next-version（下一版本的施行日）
  repealed_by)          -- 废止依据，如“《中华人民共和国民法典》第一千二百六十条”；只在 source、repeal 时有
articles(
  statute_id, seq,      -- 主键；seq 是文件内顺序
  number, sub_number,   -- 第 120 条之一 → 120, 1；structure=unnumbered 时 number 为 NULL
  label,                -- “第一百二十条之一”
  chapter,              -- “第一编 总则 / 第一章 基本规定”；司法解释等的分部标题为“三、关于担保物权 / （一）担保合同与担保物权的效力”
  text)                 -- 条文全文，开头带条号
```

`effective_to_basis`、`repealed_by` 是 2026.12.12 起新增的列，排在最后；读旧数据包时先用 `pragma table_info(statutes)` 判断有没有这两列。

同一部法规的不同版本是不同的行，`name_key` 相同、`published_on` 不同。按日期找当时有效的版本：取 `effective_from <= 日期 < effective_to`（`effective_to` 为空视为没有结束）的版本；同一天施行的多个版本以公布日期最晚的为准。

### 分部标题

中国内地的正文解析除“第X编/分编/章/节”外，还识别司法解释等文件的分部标题“一、……”（章一级）和其下的“（一）……”（节一级）。规则（`scripts/cn_text.py`，测试在 `scripts/test_build.py`）：

- 文件里已有“第X编/章/节”时不启用。
- 标题部分不超过 30 字，不含 `，。；：！？,.;:`（允许 `、`），行尾的 `\`、`**`、私用区字符不计。
- “一、……”紧接着一条新条文，或紧接着一个“（一）……”再接新条文，才算标题。序号必须递增（允许跳号，来源有时缺了“一、”），不递增的只丢弃它自己；它所在的条文里已有序号小一的“X、”项时视为列举项。全文成立的不足两个时全部作废。
- “（一）……”只在成立的“一、……”之下、紧接着新条文时成立，序号从（一）开始逐个递增，每个“一、……”下重新计数。
- 成立的标题行不再并入上一条正文或前言。

## 版本链与时效

版本链把同一文件的各个版本按时间连起来，算出每个版本的失效日期。代码（`scripts/versions.py`）与法域无关，法域只提供名称键和下面的几项设定。

- **分组**：按（法域、地区、名称键）分组；中国内地的名称键是 `name_key`，全国性文件的地区为空。修改或废止其他文件的决定（`doc_type` 为“修改、废止的决定”）和没有条号的文件（`structure=unnumbered`）不进链。以后加入的法域用官方的版本标识做链的键（欧盟 CELEX、ELI 等），没有官方标识时才用名称。
- **排序**：链内按公布日期、再按施行日期排序；同一（名称键、公布日期、施行日期）的重复行占同一个位置。
- **律迹整理的日期优先**：`jurisdictions/<法域>/statutes/` 里有同名、同公布日期的版本时，`effective_from` 取它的值（basis 记为 stated），有 `effectiveTo` 时也取它的值（`effective_to_basis = curated`）。同日有多份时，没有作为文本公布过的现行汇编（`versionKind: consolidated`）让位于原公布文本。
- **汇编文本的施行日**：本版 `effective_from` 早于公布日期、又等于链中某个更早版本的施行日（汇编文本沿用了原法施行日）时，改记为公布日期，basis 记为 publication，原值存 `originalEffectiveFrom`。
- **inherited**：链的第一版仍早于公布日期时，对法律、法律解释、行政法规、监察法规、地方性法规记为 inherited；司法解释、司法文件、部门规章保留原 basis（这些文件写明溯及的执行日期是可能的）。来源按修正、修订日期定版的文件，施行日仍早于该日期的，不分层级都记为 inherited。
- **失效日期**，按优先顺序：律迹整理的日期（curated）→ 来源写明的废止日（source，如 china-laws 的 `repealed_date`/`repealed_by`）→ `extra/repeals.json` 的废止记录（repeal，只作用于链的最后一版）→ 其他文件写明的整件废止（repeal，同样只作用于最后一版；同一地区、废止文件公布在后，且“部分条款废止”不算；修正文本照抄原来的废止条款，日期取条款里写明的施行日，没写明的不填）→ 链中后面第一个施行日严格更晚的版本的施行日（next-version）。同一天施行的几个版本区间相同，按日期取版本时以最晚公布者为准。
- **检查**：构建断言每个 `effective_to` 都晚于 `effective_from`，basis 只取上面列出的值；同样的值写进 `statutes/index.json`、每个 JSON 文件和数据包。

仍有不足（见 `dist/quality.json` 和 README 路线图）：同一天的修改决定规定了另外施行日期的（如刑法修正案（九）），改记的公布日期早于实际施行日；没有后续版本、来源也没写废止日的已废止文件没有失效日期。

### extra/repeals.json

```
{ schemaVersion: 1, notes,
  repeals[]: { repealedBy,     // 写进 repealed_by
               effectiveTo,    // 失效日期（不含当日）
               basis, source,  // 依据条文原文和出处
               region?,        // 地方性法规的地区；全国性文件不写
               documents[] } } // 被废止文件的标题
```

每个文件作用于它版本链的最后一版。找不到版本链、最后一版不止一行、或废止日之后还有版本时，构建失败。

## 案例包（cases.sqlite）

```sql
cases(id primary key, title,
  kind,                 -- 参考案例 | 指导性案例 | 公报案例 | 典型案例
  is_guiding, ref_no,   -- 入库编号、指导性案例编号或公报期号
  court, case_no, cause, judge_date, entry_date,
  category, sub_category, region, instance,
  keywords,             -- 以“、”分隔
  holding,              -- 裁判要旨 / 裁判要点 / 裁判摘要
  char_count, source_id, source_url, official_url)
case_paragraphs(case_id, seq, kind /* h2 | body */, number, text)
case_statutes(case_id, law, law_key, article, article_number)   -- 案例引用的法条，law_key 与法规包的 name_key 同一规则
```

## 仓库里的 JSON

`statutes/**.json` 和 `cases/**.json` 与上面的表一一对应，字段用驼峰命名（`publishedOn`、`effectiveFrom`、`effectiveFromBasis`、`effectiveTo`、`effectiveToBasis`、`repealedBy`、`originalEffectiveFrom`、`regionCode`……），法规的条文在 `articles[]`（或 `paragraphs[]`），案例的正文在 `paragraphs[]`。`statutes/index.json`、`cases/index.json` 是不含正文的目录。

`extra/statutes/` 是律迹整理的历史版本，构建时原样带上 `chapter` 和 `headingsSource`。原文已无可靠排版来源的旧版本，从章节未变的后一版本拷贝编章标题，并写明依据：

```
headingsSource: { from: "2017-09-01 版",
                  basis: "2017年9月1日《……决定》只修改本法第十三条，未改动章节。" }
```

## 参考表（reference/*.json）

| 文件 | 内容 |
|---|---|
| `holidays.json` | 2007–2027 年法定节假日和调休（`isOffDay=false` 是调休上班日） |
| `regions.json` | 省、地、县三级行政区划代码 |
| `crimes.json` | 856 个罪名的概念、构成、认定、处罚、法条、司法解释（约 2018 年） |
| `law-titles-en.json`、`legal-terms-en.json` | 法规名称和术语的英文译名（非官方） |
| `article-references.json` | 法条之间的引用关系（机器解析） |

## 办案资料包（practice-<法域代码>.tar.gz）

普通 ustar 格式的 tar，内容是 `jurisdictions/<法域代码>/` 的原样文件，路径以 `<法域代码>/` 开头，另加一个 `<法域代码>/pack.json`：

```
{ schemaVersion, id, kind: "practice", jurisdiction, version, counts }
```

同一份目录每次打出来的 tar 字节相同（文件按路径排序，时间、属主、权限固定）。

| 路径 | 内容 | 格式 |
|---|---|---|
| `profile/` | 法域档案 | TOML；`profile.toml` 的 `id` 是法域代码，`version` 是档案版本 |
| `statutes/` | 精选法规 | `index.json` 目录加每件一个 JSON，字段同上文“仓库里的 JSON”，另有 `versionId`、`citationTitle`；条文的 `chapter` 和文件的 `headingsSource` 由 `scripts/statute_headings.py` 从 `statutes/` 树拷入（同名、同公布日期、条号序列完全一致），发版前用 `--check` 检查 |
| `deadlines/*.json` | 期限规则表 | `{ version, status, rules[] }`，每条有 `id`、`amount`、`unit`、触发事件和依据 |
| `calendars/<法域代码>-<年>.json` | 节假日 | `{ year, status, holidays[], workdays[] }`，逐日 |
| `templates/<id>.json` + `<id>.docx` | 文书模板 | 字段定义和版面成对 |
| `doc-styles/*.json` | 文书版式 | 纸张、字体、段落、页码 |
| `review-packs/*.json` | 合同审查清单 | `{ id, version, columns[] }`，每列带 `citations` |
| `research-sources/*.json` | 检索来源目录 | `{ version, sources[] }` |
| `invoice-templates/` | 账单模板 | `.docx` |
| `research-wiki/` | 研究笔记的法域内容 | `manifest.json` 加 Markdown 页面，见下 |
| `courts.json`、`court-code-table-2015.json`、`arbitration-institutions.json`、`causes.json`、`regions.json` | 名录和代码表 | 见各文件的 `notes` |

### research-wiki/

律迹的“研究笔记”对每个法域是同一个页面，随法域变化的内容从这里读。没有这个目录的法域照常可用，只是领域用通用叫法，没有法域专属的方法页。

`manifest.json`：

```
{ schemaVersion: 1, jurisdiction, language, status, checkedOn, notes,
  tools[],   // 这个法域可用的内置检索入口：statute-search（查法条）、case-library（案例库）
  areas[],   // { id, label }：领域的稳定编号和这个法域的叫法；编号沿用律迹的通用领域表，可以增加法域自己的领域
  pages[] }  // { id, kind: "method" | "template", title, summary, file, knowledgeType? }
```

`pages[].file` 是相对 `research-wiki/` 的 Markdown 路径，文件名用 ASCII（tar 的路径上限是 100 字节）。`method` 是只读的检索方法页，页末写明条文出处和核对日期。`template` 是新建笔记时的正文骨架，不带一级标题，`knowledgeType` 是笔记类型（`issue`、`case-note`、`legislation-note`、`comparison`）。

律迹主仓库的法域登记表（`apps/server/resources/lexorder/jurisdictions/index.json`）记录每类资料在包里的相对路径，读取时由对应功能的代码校验格式。字段的不兼容改动提高 `pack.json` 的 `schemaVersion`，律迹只安装它认识的版本。

## 质量报告（dist/quality.json）

每次构建生成，作为 Release 的附件发布，不写进 `catalog.json`。

```
{ schemaVersion: 1, version, description,          // description 是各项指标的中文说明
  jurisdictions: { <法域>: { statutes: { national: {...}, local: {...} } } } }
```

每组指标：`statutes`（件数）、`missingValidity`（没有时效标注）、`byValidity`、`effectiveFromBasis`（按依据分）、`publicationDateOnly`（只有公布日期）、`consolidatedTextDates`（汇编文本改记为公布日期）、`effectiveBeforePublication`（施行日期仍早于公布日期，按依据分）、`sameNameSameDate`（同名同日重复的组数和件数）、`intervalConflicts`（同一版本链里施行区间与其他版本重叠的件数）、`effectiveTo`（有失效日期的件数，按依据分）、`changedWithoutEffectiveTo`（已修改、已废止但没有失效日期）、`leakedHeadingLines`（混进条文末尾的分部标题行）、`duplicateArticleNumbers`（有重复条号的件数）、`chains`（链数、含多个版本的链数、链内和链外件数）。

## 类案检索评估集（eval/case-search/<法域>.json）

衡量律迹案例检索排序的查询和相关度判断。`status: generated` 是 `scripts/case_eval.py` 从案例包自动生成的冒烟测试集；律师撰写并判断前 10 个结果的评估集用同一格式，`status: judged`。

```
{ schemaVersion: 1, jurisdiction, status: "generated" | "judged", notes,
  generator: { script, seed, params },             // judged 时可省略
  data: { pack: "cases", version, contentSha256 }, // 生成时所用数据包（catalog.json 的版本和摘要）
  queries[]: { id,            // "q0001"
               q,             // 查询词，空格分隔，和用户在检索框里输入的一样
               seedCase?,     // 生成时抽到的案例 id
               caseKind?,     // 参考案例 | 指导性案例 | 公报案例 | 典型案例
               judgments } }  // { <案例 id>: 2 | 1 }：2 高度相关，1 相关；没列出的视为不相关
```

生成规则：术语表取全体案例的关键词，去掉类别词、案由和罪名、地名、法院层级、裁判结果和常用词，只留在 3–200 个案例的正文里出现的词；按案例类型分配名额（固定种子）抽样，每条查询取 2–3 个出现在该案例正文、但不是它自己关键词或案由的术语。相关度：该案例本身 2；案由相同、且引用了同一法条（同一 `law_key`、同一条文标签，含“之一”）的其他案例 1。评估指标建议：已知案例的 Recall@10、MRR@10、nDCG@10、零结果率，按 `caseKind` 分开报告。
