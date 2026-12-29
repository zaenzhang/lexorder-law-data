# lexorder-law-data

律迹（Lexorder）使用的法律数据：法律法规、案例、参考表，以及每个法域办案要用的资料（期限规则、节假日、文书模板、法院名录等）。凡是离线使用、随法域切换的数据都在这里维护和发版，律迹主仓库只放程序。目前收录中国内地。数据来自公开的开源仓库和官方公开文本，逐项标明出处，供学习和研究使用。

**当前版本 2026.12.29** · [下载](https://github.com/zaenzhang/lexorder-law-data/releases/latest) · [字段说明](docs/schema.md) · [数据来源](docs/sources.md) · [版本记录](docs/release-notes.md)

| 内容 | 数量 |
|---|---:|
| 法律法规 | 45,502 件，1,615,085 条 |
| ├ 全国性文件（法律、法律解释、行政法规、监察法规、司法解释、司法文件、部门规章、规范性文件） | 8,348 件 |
| └ 地方性法规（29,321 件）和地方政府规章等（31 个省级地区） | 37,154 件 |
| 案例（参考案例 5,373、指导性案例 282、公报案例 1,391、典型案例 52） | 7,098 篇 |
| 参考表（节假日 2007–2027、行政区划、罪名、英文法规名、英文术语、法条引用关系） | 6 张 |
| 中国内地办案资料（法域档案、精选法规 75 件、期限规则 60 条、节假日 2025–2027、文书模板 61 个、版式 2 个、审查清单 6 个、法院名录 152 家和代字表 3,582 家、仲裁机构 15 家、案由、区划、研究笔记的领域叫法和方法页） | 1 包 |

## 使用

### 浏览

仓库目录按人能读的方式组织，每个目录有一份 `README.md` 目录页。

```
statutes/
  法律/<法律部门>/<名称>（<公布日期>）.json
  法律解释/  行政法规/  监察法规/  司法解释/  司法文件/
  部门规章/<制定机关>/
  规范性文件/
  地方性法规/README.md         按省份的数据包清单（文件太多，只放在数据包里）
cases/
  民事|刑事|行政|执行|国家赔偿……/<案由>/      人民法院案例库
  指导性案例/  公报案例/<年份>/  典型案例/<专题>/
reference/                     参考表（JSON）
extra/statutes/                律迹自行整理的历史版本
extra/repeals.json             律迹整理的废止记录（来源没写失效日期的）
scripts/repeals.py             从新法规的“同时废止”条款和废止决定里读出失效日期
jurisdictions/<法域代码>/       按法域的办案资料，见 jurisdictions/README.md
eval/case-search/              类案检索评估集
```

### 程序下载

每个版本是一个 GitHub Release，包含按需下载的数据包和一份目录文件：

```
https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/catalog.json
```

`catalog.json` 列出每个包的 `id`、`url`、`size`、`sha256`、数量，以及内容摘要 `contentSha256` 和内容最后一次变化所在的版本 `updatedIn`；顶层的 `notesUrl` 指向本版本的发布说明。客户端先读它，只下载需要的包，校验 `sha256` 后导入，再在本机建全文索引（SQLite FTS5 trigram 即可，中文不需要分词库）。判断有没有更新时比较 `updatedIn`，内容没变的包不必重新下载。每个版本另附质量报告 `quality.json`（缺时效、缺日期、施行区间冲突等指标）。

| 数据包 | 内容 | 大小 |
|---|---|---:|
| `statutes-national.sqlite.gz` | 全国性法律法规 | 44 MB |
| `statutes-local-<省级代码>.sqlite.gz` | 一个省的地方性法规和政府规章，共 31 个 | 2–17 MB |
| `cases.sqlite.gz` | 全部案例 | 26 MB |
| `reference.tar.gz` | 参考表 | 3 MB |
| `practice-cn-mainland.tar.gz` | 中国内地办案资料，登记在 `catalog.json` 的 `practice` 里 | 4 MB |

办案资料包和其他包不同：律迹的安装包在构建时已经带上一份固定版本，没有网络也能算期限、起草文书、核对引文；`catalog.json` 里有更新的版本时，可以在 设置 → 法规库 里更新。

字段只增加、不改变已有字段的含义；不兼容的改动会提高 `schemaVersion`。

### 注意

- `status: community` 表示来自社区整理，没有逐条核验；`draft` 表示律迹整理的草稿。引用前请对照官方文本（`officialUrl` 指向国家法律法规数据库）。
- `validity` 是来源标注的时效（有效、已修改、已废止、尚未生效）。没有标注不代表有效。
- `effectiveFromBasis: publication` 表示来源没写施行日期，`effectiveFrom` 暂记为公布日期；汇编文本沿用了原法施行日的，也改记为公布日期，原值在 `originalEffectiveFrom`。`inherited` 表示施行日期沿用自没有收录的更早文本，这一版本公布前的文本可能不同。
- `effectiveTo` 是失效日期，不含当日（这一天起不再适用）。`effectiveToBasis` 说明来由：`source` 来源写明、`curated` 律迹整理、`repeal` 废止记录（`repealedBy` 写明依据）、`next-version` 同一法规下一版本的施行日。没有 `effectiveTo` 不代表仍然有效。
- 司法解释等文件的分部标题（“一、管辖”“（一）不动产抵押”）和法律的编章一样记在条文的 `chapter` 里。
- `structure: unnumbered` 表示文件没有“第几条”结构（批复、解释、决定等），正文按段落保存。

## 来源

法律法规的主来源是 [lean-cn-law/cn-law-files](https://github.com/lean-cn-law/cn-law-files)（中文法律文献共建库），时效和施行日期取自国家法律法规数据库（经 [whthomas/china-laws](https://github.com/whthomas/china-laws)），另有 LawRefBook/Laws、13098806890/laws-data、lttxzmj/chinese-law-dataset、wesky820/rmfy-case-reader 等。完整清单、合并规则、看过但没有收录的数据见 [docs/sources.md](docs/sources.md)。

每个来源固定到具体提交（`sources.lock.json`），每个文件的 `sourceId`、`sourceUrl` 指回出处。没有声明许可的开源数据按学习、研究用途收录并标明出处。整理工作归功于各来源的作者；如果你是作者并希望调整或撤下，请提 issue。

## 路线图

两条主线：**提高已有数据的质量**，**扩充数据集和法域**。完成一项就勾掉，并记入[版本记录](docs/release-notes.md)。

### 数据质量

近期

- [ ] **时效**：15,068 件法规没有时效标注（一半以上是地方政府规章），对照国家法律法规数据库补 `validity` 和 `officialUrl`。
- [ ] **失效日期**（部分完成）：已新增 `effectiveTo`（不含当日）和依据 `effectiveToBasis`，9,563 个版本有了失效日期：按版本链 9,488、来源写明 42、律迹整理 24、《民法典》第一千二百六十条废止的九部法律 9。还缺：没有后续版本、来源也没写废止日的已废止文件（《民法典》名单以外，现有 2,806 件标为已废止但没有失效日期），法释〔2020〕16 号一次废止的 116 件司法解释，以及律迹主程序里写死的民法典废止名单（新数据发布后删除）。
- [ ] **施行日期**：2,832 件只有公布日期，从“自……起施行”条款、修改决定和官方页面补齐。汇编文本沿用原法施行日的 213 个版本已改记为公布日期；其中由同一天的修改决定另定施行日期的（如刑法修正案（九）），按决定推算实际施行日。
- [ ] **编章目录**：司法解释的“一、……”分部标题已识别，精选法规 75 件中 49 件有编章目录。公司法 1993/2005 版还没有，需要在能访问官方网站的电脑上按原文补（`extra/statutes/` 的 `headingsSource`）。
- [ ] **条号**：12 件全国性文件有重复条号，修正切条规则，构建时把条号重复列为错误。
- [x] **质量报告**：每次构建输出 `quality.json`（缺时效、只有公布日期、施行日早于公布日、同名同日重复、施行区间冲突、已修改或已废止但没有失效日期、漏进正文的标题行、重复条号、版本链），随 Release 发布。
- [ ] **类案检索评估集**：现有自动生成的冒烟测试集（`eval/case-search/`）。下一步请律师写 30–50 个查询，并对前 10 个结果判断相关度。

中期

- [ ] **法院名录**：详细名录 152 家，另有 2015 年代字表 3,582 家；补全全国中级、基层法院和林区、农垦、铁路法院，按现行设置更新代字和区划码。
- [ ] **仲裁机构**：补全各地仲裁委员会和劳动人事争议仲裁委员会。
- [ ] **核对草稿表**：节假日、案由、期限规则逐项对照官方文件，核对过的标注日期。
- [ ] **罪名表**：按刑法修正案（十一）（十二）和最新罪名规定更新（现为 2018 年前后的整理）。
- [ ] **抽查**：按效力层级抽样对照官方原文，记录差错率。
- [ ] **案例字段**：统一法院、案号、裁判日期格式，关联法条可跳转到条文。

远期

- [ ] **版本链**：同一法规的各版本已按地区和名称连成链，可按日期取当时有效的版本；以后改用官方编号做链的标识（其他法域用 ELI、CELEX 等），并补齐缺失的历史版本。
- [ ] **增量包**：客户端只下载上一版本之后的变化。
- [ ] **CI 检查**：质量指标变差时提示。

### 新数据集（中国内地）

需要访问官方站点（flk.npc.gov.cn、court.gov.cn、spp.gov.cn、gov.cn 等）的项目，云端构建环境访问不到，在本地抓取后作为固定来源提交。

- 近期：最高人民检察院指导性案例；继续补全部门规章；人民法院案例库新增的参考案例。
- 中期：各地高级法院的指导意见和裁判指引（按省份拆包）；约 6 万条法律条文英译（可选包）；诉讼费标准和各地人身损害赔偿计算标准（按年份和省份）。
- 远期：CAIL、LeCaRD 等研究语料做成单独的可选包，不进默认下载。

### 新法域

除中国内地以外的法域在律迹里目前只是占位配置，律师核对前保持停用。加入一个法域的步骤：在 `docs/sources.md` 登记来源和固定提交 → 按 `docs/schema.md` 导出法规和案例，生成独立数据包并在 `catalog.json` 标注 `jurisdiction` → 在 `jurisdictions/<法域代码>/` 放办案资料（节假日、法院、期限规则、文书模板等，见 `jurisdictions/README.md`）→ 律师核对后在律迹里启用。

| 法域 | 代码 | 可能的来源 |
|---|---|---|
| 香港特别行政区 | `cn-hk` | 电子版香港法例（官方 XML）、司法机构判案书 |
| 德国 | `de` | gesetze-im-internet.de（官方 XML）、openlegaldata.io |
| 澳门特别行政区 | `cn-mo` | 澳门印务局法例 |
| 台湾地区 | `cn-tw` | 全国法规资料库（开放数据） |

先做哪个，按律迹的使用需要决定。

## 构建和发版

只需要 Python 3 标准库。

```
git fetch --tags                             # updatedIn 要和上一个发布版本比较
scripts/fetch_sources.sh /tmp/sources       # 按 sources.lock.json 取各来源
python3 scripts/build.py --sources /tmp/sources --repo . --dist dist --version <YYYY.MM.DD>
python3 scripts/statute_headings.py --repo .  # 把编章标题拷进精选法规
python3 -m unittest scripts/test_build.py
```

构建会重写 `statutes/`、`cases/`、`reference/` 和 `catalog.json`，并在 `dist/` 生成数据包和质量报告 `quality.json`。生成结果不手工修改；`extra/` 和 `jurisdictions/` 由律迹人工维护，构建只读取、不改写（精选法规的编章标题由 `statute_headings.py` 从 `statutes/` 树拷入）。只改了 `jurisdictions/` 时，可以单独打办案资料包，不需要取来源；它同时改写 `catalog.json` 里 `practice` 的条目：

```
python3 scripts/practice.py --repo . --dist dist --version <YYYY.MM.DD>
```

类案检索评估集由案例包生成：`python3 scripts/case_eval.py --pack dist/cases.sqlite.gz --catalog catalog.json --repo . --out eval/case-search/cn-mainland.json`。

发版：重新构建并提交，推送 `v<版本号>` tag，`.github/workflows/release.yml` 会跑单元测试和编章检查，重新构建数据包（每个包的 `contentSha256` 必须与提交的 `catalog.json` 一致，`updatedIn` 取提交的值）并创建 Release，附上 `quality.json`。Release 里的 `catalog.json` 是校验值的准绳。

### 发版节奏

- **常规版本**：每月上旬一次。手工把 `sources.lock.json` 里各来源的提交号改到最新 → 取来源、构建 → 写本版的发布说明 `docs/release-notes/v<版本号>.md`（同时更新 `docs/release-notes.md`，发布流程用它作 Release 描述）→ 合并 → 由维护者推 tag。不设定时任务，发版要有人推 tag。
- **修正版本**：发现错误随时发。同一天再发一版用 `YYYY.MM.DD.1`。版本号补零，按文本比较即是先后顺序。
- **发布说明**：每个版本一份，写给使用者：新增、变更、修复、已知问题。
- **只提示真正的更新**：每个包的 `updatedIn` 是内容最后一次变化所在的版本，由 `contentSha256` 与上一个发布 tag 的 `catalog.json` 比较得出。律迹只在 `updatedIn` 晚于已安装版本时提示更新。

## 参与

数据有错漏或想认领路线图上的某一项，欢迎提 issue 或 PR。
