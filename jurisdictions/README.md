# 按法域的办案资料

每个法域一个文件夹，文件夹名是律迹里的法域代码。里面是律迹在这个法域办案要用、又不属于大型法规库和案例库的资料：法域档案、期限规则、节假日、文书模板和版式、审查清单、法院和仲裁机构名录、案由、行政区划，以及律迹逐条整理过的精选法规。

这些资料由律迹人工维护，直接在本仓库修改；`scripts/build.py` 不会重写它们。发版时每个文件夹原样打成一个办案资料包 `practice-<法域代码>.tar.gz`，登记在 `catalog.json` 的 `practice` 里。律迹的安装包在构建时带上一份固定版本，装好就能离线使用；之后可以在 设置 → 法规库 里更新到新版本，不用等律迹发新版。

| 法域 | 代码 | 状态 |
|---|---|---|
| 中国内地 | [`cn-mainland`](cn-mainland/README.md) | 在用，全部为草稿，律师核对前请对照官方文本 |

## 新增一个法域

1. 建 `jurisdictions/<法域代码>/`，按 `cn-mainland` 的目录放资料，没有的种类不放。
2. 在 `docs/sources.md` 登记每类资料的出处。
3. 在 `scripts/practice.py` 的 `TITLES` 里加上这个包的标题。
4. 律迹主仓库的法域登记表 `apps/server/resources/lexorder/jurisdictions/index.json` 把这个法域的 `resources` 指向 `law-data/<法域代码>/…`，并在 `law-data.lock.json` 里固定版本。
