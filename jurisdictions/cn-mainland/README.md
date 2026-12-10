# 中国内地办案资料

律迹主仓库（zaenzhang/LexOrder）原先随安装包携带的中国内地资料，2026-12-10 起改在这里维护。全部标为 `draft`：由律迹整理，没有经过执业律师逐条核对。

| 路径 | 内容 | 数量 | 出处和核对记录 |
|---|---|---:|---|
| `profile/` | 法域档案：期间、引注、案号、术语、程序、法院层级、请求权基础 | 0.1.4 版 | `profile/sources.toml`、`profile/verification/` |
| `statutes/` | 精选法规，含公司法、劳动法等的历史版本，逐条带条号，引文核对以它为基准 | 75 件，8,305 条 | 每件的 `sourceUrl`（最高人民法院、国家法律法规数据库等官方页面） |
| `deadlines/` | 期限规则：民事、行政、执行、劳动仲裁、商事仲裁 | 60 条 | `deadlines/VERIFY-DL.md` 逐条列出依据条文 |
| `calendars/` | 法定节假日和调休 | 2025–2027 年 | 国务院办公厅年度通知，见 `calendars/README.md` |
| `templates/` | 文书模板（`.json` 字段定义和 `.docx` 版面成对） | 61 个 | 最高人民法院等发布的示范文本和要素式文书，见各 `.json` 的 `sources` |
| `doc-styles/` | 文书版式：法院常用版式、GB/T 9704 公文格式 | 2 个 | 文件内注明 |
| `review-packs/` | 合同审查清单：买卖、租赁、借款担保、劳动、股权转让、数据处理 | 6 个 | 每一项的 `citations` |
| `research-sources/` | 法律检索来源目录（官方库和商业库的入口） | 1 份 | 文件内注明核对日期 |
| `invoice-templates/` | 律师费账单模板 | 1 个 | 律迹自制 |
| `research-wiki/` | 研究笔记的领域叫法、类案检索和新旧法衔接方法页、类案检索报告模板 | 18 个领域，3 页 | 各页末尾的“出处” |
| `courts.json` | 法院名录（名称、层级、代字、地址等） | 152 家 | 文件内 `notes` |
| `court-code-table-2015.json` | 各级法院代字表 | 3,582 家 | 最高人民法院 2015 年发布的代字表，由 `scripts/build_court_code_table.py` 从原始 .docx 生成；此后的增设、撤并、更名没有反映 |
| `arbitration-institutions.json` | 仲裁机构 | 15 家 | 文件内注明 |
| `causes.json` | 民事、行政案由和刑事罪名 | 23 组 | 文件内 `referenceSources` |
| `regions.json` | 省、地、县三级行政区划，供级联选择 | 31 个省级地区 | china-division 2.7.0（国家统计局 2023 年统计用区划） |

`templates/_build/` 和 `invoice-templates/_build/` 是生成 `.docx` 版面的脚本，随资料一起保留。

## 修改

直接改文件并提交。改动法规、期限规则或节假日时，在对应的核对记录里写明依据和日期。律迹读取这些文件的格式由主仓库的代码校验；改字段前先看 `docs/schema.md` 的“办案资料包”一节。

精选法规的编章标题（条文的 `chapter`、文件的 `headingsSource`）不手工改：由 `scripts/statute_headings.py --repo .` 从 `statutes/` 树拷入（同名、同公布日期、条号序列完全一致），发版时用 `--check` 检查。精选法规写明的施行和失效日期，构建时优先用于全国性法规库里同名、同公布日期的版本。
