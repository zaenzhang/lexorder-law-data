# 数据结构

约定：字段只增加，不改变已有字段的含义。不兼容的改动提高 `schemaVersion`。

## catalog.json

```
{ schemaVersion, version, jurisdiction, summary, sources[], packs[] }
packs[]: { id, kind: statutes|cases|reference, title, version, schemaVersion, file, url,
           size, sha256,          // 压缩后文件
           rawSize, rawSha256,    // 解压后文件
           counts, region?, regionCode? }
```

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
| `causes.json` | 民事、行政案由和刑事罪名 |
| `courts.json` | 法院名录（首批） |
| `arbitration-institutions.json` | 仲裁机构 |
| `crimes.json` | 856 个罪名的概念、构成、认定、处罚、法条、司法解释（约 2018 年） |
| `law-titles-en.json`、`legal-terms-en.json` | 法规名称和术语的英文译名（非官方） |
| `article-references.json` | 法条之间的引用关系（机器解析） |
