# lexorder-law-data

律迹（Lexorder）使用的中国内地法律数据源：法律法规、案例和办案常用的参考表。数据全部来自公开的开源仓库和官方公开文本，逐项标明出处，供学习和研究使用。

当前版本 **2026.12.09**

| 内容 | 数量 |
|---|---:|
| 法律法规文件 | 32,213 件，1,190,341 条 |
| 其中全国性文件（法律、法律解释、行政法规、监察法规、司法解释、司法文件、部门规章） | 6,717 件 |
| 其中地方性法规（31 个省级地区） | 25,496 件 |
| 案例（人民法院案例库参考案例 5,373、指导性案例 282、公报案例 1,391、典型案例 52） | 7,098 篇 |
| 参考表 | 9 张 |

## 怎么用

**直接看**：仓库里的目录就是按人能读的方式组织的，每个目录有一份 `README.md` 目录页。

```
statutes/
  法律/<法律部门>/<名称>（<公布日期>）.json        宪法、民法商法、刑法、行政法、经济法、社会法、诉讼与非诉讼程序法……
  法律解释/  行政法规/  监察法规/  司法解释/  司法文件/
  部门规章/<制定机关>/
  地方性法规/README.md                              按省份的数据包清单（文件太多，不逐个放进仓库）
cases/
  民事|刑事|行政|执行|国家赔偿……/<案由>/            人民法院案例库
  指导性案例/  公报案例/<年份>/  典型案例/<专题>/
reference/                                          节假日、行政区划、案由、法院、仲裁机构、罪名、英文译名、法条引用关系
```

**程序下载**：每个版本是一个 GitHub Release，里面是按需下载的数据包和一份目录文件。

- 目录文件固定地址：`https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json`
- `catalog.json` 列出每个包的 `id`、`url`、`size`、`sha256`、数量。客户端先读它，只下载需要的包，校验 `sha256` 后使用。
- 数据包是 gzip 压缩的 SQLite 文件，不带全文索引。客户端导入后在本机建全文索引（SQLite FTS5 trigram 即可，中文不需要分词库）。

| 数据包 | 内容 | 大小 |
|---|---|---:|
| `statutes-national.sqlite.gz` | 全国性法律法规 | 37 MB |
| `statutes-local-<省级代码>.sqlite.gz` | 某一省的地方性法规，共 31 个 | 每个 1.5–14 MB |
| `cases.sqlite.gz` | 全部案例 | 26 MB |
| `reference.tar.gz` | 参考表（JSON） | 3 MB |

表结构和字段见 [docs/schema.md](docs/schema.md)。约定：字段只增加，不改变已有字段的含义；不兼容的改动会提高 `schemaVersion`。

## 来源

完整清单、各来源取了什么、还有哪些公开数据没有收录以及原因，见 [docs/sources.md](docs/sources.md)。每个来源固定到具体提交，记录在 `sources.lock.json`；每个文件里的 `sourceId`、`sourceUrl` 指回它的出处。

法律法规和裁判文书是官方文件。整理工作归功于各来源仓库的作者；如果你是某个来源的作者并希望调整或撤下，请提 issue。

## 使用时请注意

- `status: community` 表示来自社区整理，律迹没有逐条核验。引用前请对照官方文本（法规文件里的 `officialUrl` 指向国家法律法规数据库）。
- `validity` 是来源标注的时效（有效、已修改、已废止、尚未生效），没有标注的不代表有效。
- `effectiveFromBasis: publication` 表示来源没有写明施行日期，`effectiveFrom` 暂记为公布日期（共 1,501 件）。
- `structure: unnumbered` 表示这份文件没有“第几条”的结构（批复、解释、决定等），正文按段落保存。
- `reference/crimes.json` 整理于 2018 年前后，此后的刑法修正案和司法解释没有反映。

## 路线图

接下来要补的法域、数据集和质量改进见 [ROADMAP.md](ROADMAP.md)。

## 重新生成和发版

只需要 Python 3 标准库。

```
scripts/fetch_sources.sh /tmp/sources                                  # 按 sources.lock.json 取各来源
python3 scripts/build.py --sources /tmp/sources --repo . --dist dist --version 2026.12.09
```

构建会重写 `statutes/`、`cases/`、`reference/` 里由来源生成的文件和 `catalog.json`，并在 `dist/` 里生成数据包。发版步骤：更新 `sources.lock.json` 里的提交号，重新构建并提交，然后推送 `v<版本号>` 的 tag，`.github/workflows/release.yml` 会重新构建数据包并创建 Release。Release 里的 `catalog.json` 是校验值的准绳。

`extra/statutes/` 是律迹自己整理的历史版本；`reference/` 里的 `causes.json`、`courts.json`、`arbitration-institutions.json` 由律迹维护，不由脚本生成。

数据有错漏，欢迎提 issue 或 PR。
