# 数据结构

约定：字段只增加，不改变已有字段的含义。不兼容的改动提高 `schemaVersion`。

## catalog.json

```
{ schemaVersion, version, jurisdiction, summary, sources[], packs[], practice[] }
packs[]: { id, kind: statutes|cases|reference, jurisdiction, title, version, schemaVersion, file, url,
           size, sha256,          // 压缩后文件
           rawSize, rawSha256,    // 解压后文件
           counts, region?, regionCode? }
practice[]: 字段同 packs[]，kind 固定为 practice，每个法域一项
```

办案资料包单独列在 `practice` 里：早于它发布的客户端不认识 `practice` 这种包，放进 `packs` 会让它们读不了整个目录。

## 法规包（statutes-*.sqlite）

```sql
meta(key, value)        -- kind, pack, version, schemaVersion, jurisdiction
statutes(
  id primary key,       -- flk-<国家法律法规数据库编号> | lawrefbook-… | lawsdata-… | lexorder-…
  title, short_name,
  name_key,             -- 去掉“中华人民共和国”、空白和书名号后的名称，用来按名称查
  level,                -- 法律 | 法律解释 | 行政法规 | 监察法规 | 司法解释 | 司法文件 | 部门规章 | 地方性法规
  branch,               -- 法律部门，仅 level=法律：宪法、宪法相关法、民法商法、行政法、经济法、社会法、刑法、诉讼与非诉讼程序法……
  issuer,               -- 制定机关，仅部门规章
  region, region_code,  -- 省级地区和两位代码，仅地方性法规
  office,               -- 来源记载的制定或发布机关
  doc_type,             -- 来源的原始分类（如“修改、废止的决定”）
  doc_number,           -- 文号
  published_on, effective_from,
  effective_from_basis, -- stated | publication
  effective_to,
  validity,             -- 有效 | 已修改 | 已废止 | 尚未生效 | NULL（来源未标注）
  structure,            -- articles | unnumbered
  official_url, source_id, source_url, status, article_count,
  extra)                -- JSON：preamble（条文之前的文字）、appendix（条文之后的附件）等
articles(
  statute_id, seq,      -- 主键；seq 是文件内顺序
  number, sub_number,   -- 第 120 条之一 → 120, 1；structure=unnumbered 时 number 为 NULL
  label,                -- “第一百二十条之一”
  chapter,              -- “第一编 总则 / 第一章 基本规定”
  text)                 -- 条文全文，开头带条号
```

同一部法规的不同版本是不同的行，`name_key` 相同、`published_on` 不同。按日期找当时有效的版本：取 `effective_from` 不晚于该日的最新一版。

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

`statutes/**.json` 和 `cases/**.json` 与上面的表一一对应，字段用驼峰命名（`publishedOn`、`effectiveFrom`、`regionCode`……），法规的条文在 `articles[]`（或 `paragraphs[]`），案例的正文在 `paragraphs[]`。`statutes/index.json`、`cases/index.json` 是不含正文的目录。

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
| `statutes/` | 精选法规 | `index.json` 目录加每件一个 JSON，字段同上文“仓库里的 JSON”，另有 `versionId`、`citationTitle` |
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
