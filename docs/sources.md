# 数据来源

## 已收录

| 来源 | 取用内容 | 许可 | 固定提交 |
|---|---|---|---|
| [whthomas/china-laws](https://github.com/whthomas/china-laws) | 国家法律法规数据库（flk.npc.gov.cn）全量同步，另含发改委、商务部规章 | MIT | `fc520b5a25`（2026-12-09） |
| [LawRefBook/Laws](https://github.com/LawRefBook/Laws) | 部门规章、典型案例，以及国家库副本之外的补充 | 未声明 | `8cb05f0dfd`（2026-11-18） |
| [13098806890/laws-data](https://github.com/13098806890/laws-data) | 司法解释补充、最高人民法院公报（司法文件、案例）、英文译名、法条引用关系 | MIT | `a11f7406a5`（2026-08-10） |
| [lttxzmj/chinese-law-dataset](https://github.com/lttxzmj/chinese-law-dataset) | 最高人民法院指导性案例、公报案例 | CC0-1.0 | `f48860eb19`（2026-11-16） |
| [wesky820/rmfy-case-reader](https://github.com/wesky820/rmfy-case-reader) | 人民法院案例库参考案例（Resources/seed_cases.sqlite.gz） | MIT | `cd89999960`（2026-11-30） |
| [NateScarlet/holiday-cn](https://github.com/NateScarlet/holiday-cn) | 法定节假日和调休 | MIT | `204cfdac67`（2026-12-09） |
| [modood/Administrative-divisions-of-China](https://github.com/modood/Administrative-divisions-of-China) | 行政区划代码 | WTFPL | `c49d495b40`（2025-12-27） |
| [liuhuanyong/CrimeKgAssitant](https://github.com/liuhuanyong/CrimeKgAssitant) | 罪名知识（约 2018 年） | 未声明 | `9945d046e9`（2018-12-15） |
| 律迹自行整理 | 公司法、劳动法、劳动合同法、行政诉讼法、仲裁法的 10 个历史版本（`extra/statutes/`）；中国内地办案资料（`jurisdictions/cn-mainland/`，2026-12-10 从律迹主仓库 zaenzhang/LexOrder@f95ff75 迁入，各项出处见该目录的 README） | — | — |

“未声明”表示来源仓库没有许可文件。这部分数据按学习、研究用途收录并标明出处，作者有异议时会撤下。

### 合并规则

法规按下面的顺序合并，同一名称、同一公布日期只留先出现的一份：

1. **whthomas/china-laws**：国家法律法规数据库的全量同步，带时效和官方链接，是主来源（28,267 件）。
2. **LawRefBook/Laws**：补部门规章（国家库副本只有发改委、商务部两家），以及主来源没有的历史版本和较新的合并文本（3,123 件）。公布日期相差 7 天以内的视为同一版本。
3. **13098806890/laws-data**：补主来源里没有的司法解释等，以及《最高人民法院公报》刊载的司法文件（813 件）。
4. **律迹自行整理的历史版本**（10 件）。

案例：人民法院案例库 5,652 篇为主；指导性案例按编号去重后补 3 篇；公报案例按标题去重，两个来源合计 1,391 篇；另有按专题整理的典型案例 52 篇。

## 看过但没有收录

这些是公开的中文法律数据，主要用途是训练和评测模型，不是给律师查的资料，体量也大。没有放进数据包，需要时可以另做成可选包。

| 来源 | 内容 | 没有收录的原因 |
|---|---|---|
| open-compass/LawBench | 20 项法律任务的评测题，约 2.6 GB | 模型评测集 |
| china-ai-law-challenge/CAIL2018–2021、thunlp/CAIL | 法研杯历年赛题；2018 年为 268 万份刑事文书（需另行下载） | 模型训练和评测集，裁判文书已脱敏切分，不适合当案例看 |
| myx666/LeCaRD、THUIR/LeCaRDv2 | 类案检索评测集 | 评测集 |
| thunlp/jec-qa | 司法考试题 2.6 万道（数据需另行下载） | 仓库内没有数据文件 |
| liuhuanyong/CrimeKgAssitant 的问答语料 | 20 万条法律咨询问答 | 网民咨询问答，质量参差；同仓库的罪名知识已收录 |
| liuhuanyong/LawCrimeMining | 刑事文书信息抽取样例 | 样例数据 |
| FudanDISC/DISC-LawLLM、AndrewZhe/lawyer-llama、pengxiao-song/LaWGPT、LiuHC0428/LAW-GPT、irlab-sdu/fuzi.mingcha、siat-nlp/HanFei、CSHaitao/LexiLaw、PKU-YuanGroup/ChatLaw、zhihaiLLM/wisdomInterrogatory | 法律大模型的微调和评测数据 | 模型训练数据，多为机器生成的问答 |
| lvwzhen/law-cn-ai、ImCa0/just-laws、risshun/Chinese_Laws | 法律法规 Markdown | 内容已被主来源覆盖 |
| 13098806890/laws-data 的英文条文译本 | 6 万条现行法律条文的英译 | 体量约 100 MB，先只收了名称和术语译名；需要时做成可选包 |

## 官方站点

下面这些站点是源头，但构建环境无法直接访问，目前通过上面的同步仓库间接取得，或暂缺：

| 站点 | 状态 |
|---|---|
| 国家法律法规数据库 flk.npc.gov.cn | 经 whthomas/china-laws 全量同步 |
| 人民法院案例库 rmfyalk.court.gov.cn | 经 wesky820/rmfy-case-reader 取得 5,652 篇，需登录的增量暂缺 |
| 最高人民法院公报 gongbao.court.gov.cn | 经 laws-data、chinese-law-dataset 取得 |
| 最高人民检察院指导性案例 spp.gov.cn | 暂缺 |
| 国家规章库 gov.cn/zhengce/xxgk/gjgzk | 暂缺；部门规章目前来自 LawRefBook（53 个部门）和 china-laws（发改委、商务部） |
| 中国裁判文书网 wenshu.court.gov.cn | 需登录且禁止批量获取，不收录 |
