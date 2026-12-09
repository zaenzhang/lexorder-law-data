# lexorder-law-data

律迹（Lexorder）使用的中国内地法规与案例数据源。数据以 JSON 发布，客户端在“设置 → 法规库”里下载后即可离线查询和核对引用。

## 内容

| 目录 | 内容 | 数量 |
|---|---|---|
| `statutes/` | 法律、司法解释、行政法规、部门规章，含历史版本。一部法的一个版本一个文件，按条拆分 | 见 `manifest.json` |
| `cases/` | 人民法院案例库的参考案例和指导性案例，按民事、刑事、行政、执行等分类，含裁判要旨、关键词、关联法条和分段正文 | 见 `manifest.json` |

- `manifest.json`：本次发布的版本号、数量和来源。
- `statutes/index.json`、`cases/index.json`：目录索引，客户端先读它。
- `statutes/import-report.json`：没有条文结构而跳过的文件，以及未能解析的文件。

## 字段说明

法规文件里的 `effectiveFromBasis`：
- `stated`：数据源写明了施行日期。
- `publication`：数据源没有写明施行日期，`effectiveFrom` 暂记为公布日期，使用时请核对。

`status` 为 `community` 表示来自社区整理、未经律迹逐条核验。

## 来源

- 法规正文整理自 [LawRefBook/Laws](https://github.com/LawRefBook/Laws)，其内容源自国家法律法规数据库。另有 12 个历史版本由律迹自官方发布页整理。
- 案例整理自 [wesky820/rmfy-case-reader](https://github.com/wesky820/rmfy-case-reader) 的内置案例库。

法律法规和裁判文书属于官方文件。本仓库的整理脚本在 `scripts/`。

## 重新生成

```
python3 scripts/export_cases.py <seed.sqlite> cases <来源提交号>
npx tsx scripts/export_statutes.ts <Laws 目录> <来源提交号> <补充版本目录> statutes
```

数据有错漏，欢迎提 issue 或 PR。
