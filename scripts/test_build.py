"""Tests for the mainland China text rules (scripts/cn_text.py) and the headings in the statutes/ tree.

  python3 -m unittest scripts/test_build.py

The snippets are copied verbatim from the pinned sources (leading full-width spaces included). The golden
heading lists read the committed statutes/ tree, so no sources are needed.
"""
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cn_law_files, repeals, versions  # noqa: E402
from cn_text import heading_candidate, leaked_headings, name_key, split_articles  # noqa: E402

REPO = os.path.dirname(HERE)


def parse(text):
    return split_articles(text.split("\n"))


def chapters(text):
    return {a["label"]: a.get("chapter") for a in parse(text)[1]}


def texts(text):
    return {a["label"]: a["text"] for a in parse(text)[1]}


# china-laws: 最高人民法院关于适用《中华人民共和国民法典》有关担保制度的解释 (法释〔2020〕28号), excerpts
GUARANTEE = """\
　　二、关于保证合同
　　第二十五条　当事人在保证合同中约定了保证人在债务人不能履行债务或者无力偿还债务时才承担保证责任等类似内容，具有债务人应当先承担责任的意思表示的，人民法院应当将其认定为一般保证。
　　当事人在保证合同中约定了保证人在债务人不履行债务或者未偿还债务时即承担保证责任、无条件承担保证责任等类似内容，不具有债务人应当先承担责任的意思表示的，人民法院应当将其认定为连带责任保证。
　　第三十六条　第三人向债权人提供差额补足、流动性支持等类似承诺文件作为增信措施，具有提供担保的意思表示，债权人请求第三人承担保证责任的，人民法院应当依照保证的有关规定处理。
　　第三人向债权人提供的承诺文件，具有加入债务或者与债务人共同承担债务等意思表示的，人民法院应当认定为民法典第五百五十二条规定的债务加入。
　　前两款中第三人提供的承诺文件难以确定是保证还是债务加入的，人民法院应当将其认定为保证。
　　第三人向债权人提供的承诺文件不符合前三款规定的情形，债权人请求第三人承担保证责任或者连带责任的，人民法院不予支持，但是不影响其依据承诺文件请求第三人履行约定的义务或者承担相应的民事责任。
　　三、关于担保物权
　　（一）担保合同与担保物权的效力
　　第三十七条　当事人以所有权、使用权不明或者有争议的财产抵押，经审查构成无权处分的，人民法院应当依照民法典第三百一十一条的规定处理。
　　当事人以依法被查封或者扣押的财产抵押，抵押权人请求行使抵押权，经审查查封或者扣押措施已经解除的，人民法院应予支持。抵押人以抵押权设立时财产被查封或者扣押为由主张抵押合同无效的，人民法院不予支持。
　　第四十五条　当事人约定当债务人不履行到期债务或者发生当事人约定的实现担保物权的情形,担保物权人有权将担保财产自行拍卖、变卖并就所得的价款优先受偿的，该约定有效。因担保人的原因导致担保物权人无法自行对担保财产进行拍卖、变卖，担保物权人请求担保人承担因此增加的费用的，人民法院应予支持。
　　当事人依照民事诉讼法有关"实现担保物权案件"的规定，申请拍卖、变卖担保财产，被申请人以担保合同约定仲裁条款为由主张驳回申请的，人民法院经审查后，应当按照以下情形分别处理：
　　（一）当事人对担保物权无实质性争议且实现担保物权条件已经成就的，应当裁定准许拍卖、变卖担保财产；
　　（二）当事人对实现担保物权有部分实质性争议的，可以就无争议的部分裁定准许拍卖、变卖担保财产，并告知可以就有争议的部分申请仲裁；
　　（三）当事人对实现担保物权有实质性争议的，裁定驳回申请，并告知可以向仲裁机构申请仲裁。
　　债权人以诉讼方式行使担保物权的，应当以债务人和担保人作为共同被告。
　　（二）不动产抵押
　　第四十六条　不动产抵押合同生效后未办理抵押登记手续，债权人请求抵押人办理抵押登记手续的，人民法院应予支持。"""

# china-laws: 最高人民法院关于适用《中华人民共和国行政诉讼法》的解释 (法释〔2018〕1号), excerpts
ADMIN_LITIGATION = """\
四、证据
第三十四条　根据行政诉讼法第三十六条第一款的规定，被告申请延期提供证据的，应当在收到起诉状副本之日起十五日内以书面方式向人民法院提出。人民法院准许延期提供的，被告应当在正当事由消除后十五日内提供证据。逾期提供的，视为被诉行政行为没有相应的证据。

第四十七条　根据行政诉讼法第三十八条第二款的规定，在行政赔偿、补偿案件中，因被告的原因导致原告无法就损害情况举证的，应当由被告就该损害情况承担举证责任。

对于各方主张损失的价值无法认定的，应当由负有举证责任的一方当事人申请鉴定，但法律、法规、规章规定行政机关在作出行政行为时依法应当评估或者鉴定的除外；负有举证责任的当事人拒绝申请鉴定的，由其承担不利的法律后果。

当事人的损失因客观原因无法鉴定的，人民法院应当结合当事人的主张和在案证据，遵循法官职业道德，运用逻辑推理和生活经验、生活常识等，酌情确定赔偿数额。

五、期间、送达

第四十八条　期间包括法定期间和人民法院指定的期间。

期间以时、日、月、年计算。期间开始的时和日，不计算在期间内。"""

# LawRefBook: 最高人民法院关于适用《民事诉讼法》的解释(2015-01-30).md, whose copy lost "一、管辖"; excerpts
OLD_CIVIL_PROCEDURE = """\
# 最高人民法院关于适用《中华人民共和国民事诉讼法》的解释

2015年2月4日 施行

<!-- INFO END -->

中华人民共和国最高人民法院

第一条 民事诉讼法第十八条第一项规定的重大涉外案件，包括争议标的额大的案件、案情复杂的案件，或者一方当事人人数众多等具有重大影响的案件。

第二条 专利纠纷案件由知识产权法院、最高人民法院确定的中级人民法院和基层人民法院管辖。

海事、海商案件由海事法院管辖。

## 二、回避

第四十三条 审判人员有下列情形之一的，应当自行回避，当事人有权申请其回避：

## 三、诉讼参加人

第五十条 法人的法定代表人以依法登记的为准，但法律另有规定的除外。依法不需要办理登记的法人，以其正职负责人为法定代表人；没有正职负责人的，以其主持工作的副职负责人为法定代表人。"""

# china-laws: 最高人民法院关于适用《中华人民共和国民事诉讼法》的解释 (2022), the table of contents before the text
CIVIL_PROCEDURE_CONTENTS = """\
最高人民法院
关于适用《中华人民共和国民事诉讼法》的
解释
目　　录
一、管辖
二、回避
三、诉讼参加人
2012年8月31日，第十一届全国人民代表大会常务委员会第二十八次会议通过了《全国人民代表大会常务委员会关于修改〈中华人民共和国民事诉讼法〉的决定》。
一、管辖
第一条　民事诉讼法第十九条第一项规定的重大涉外案件，包括争议标的额大的案件、案情复杂的案件，或者一方当事人人数众多等具有重大影响的案件。
二、回避
第四十三条　审判人员有下列情形之一的，应当自行回避，当事人有权申请其回避："""

# LawRefBook: 第三次全国人口普查办法(1982-02-19).md, article 6 ends with an item of a 一、二、 list
CENSUS = """\
第六条 人口普查的项目，按人填报的项目，为十三项：

一、姓名

二、与户主的关系

三、性别

按户填报的项目，为六项：

一、户的类别（家庭户或集体户）

二、本户住址编号

三、本户人数

四、本户一九八一年出生人数

五、本户一九八一年死亡人数（死亡人口的姓名、性别、死亡时年龄按生产队和居民小组登记）

六、有常住户口、已外出一年以上的人数

第七条 一九八二年七月一日零时（即六月三十日二十四时），为全国人口普查登记的标准时间。"""

# LawRefBook: 行业标准管理办法(1990-08-24).md, a stray "（一）" line with no part heading above it
INDUSTRY_STANDARDS = """\
第十六条 行业标准代号由国务院标准化行政主管部门规定。

行业标准的编号由行业标准代号、标准顺序号及年号组成。

（一）强制性行业标准编号

第十七条 行业标准归口部门应在行业标准发布后三十日内，将已发布的行业标准及编制说明连同发布文件各一份，送国务院标准化行政主管部门备案。"""


class Headings(unittest.TestCase):
    def test_part_and_sub_part(self):
        ch = chapters(GUARANTEE)
        self.assertEqual(ch["第二十五条"], "二、关于保证合同")
        self.assertEqual(ch["第三十六条"], "二、关于保证合同")
        self.assertEqual(ch["第三十七条"], "三、关于担保物权 / （一）担保合同与担保物权的效力")
        self.assertEqual(ch["第四十五条"], "三、关于担保物权 / （一）担保合同与担保物权的效力")
        self.assertEqual(ch["第四十六条"], "三、关于担保物权 / （二）不动产抵押")

    def test_heading_lines_leave_the_text(self):
        t = texts(GUARANTEE)
        self.assertTrue(t["第三十六条"].endswith("承担相应的民事责任。"))
        self.assertTrue(t["第四十五条"].endswith("应当以债务人和担保人作为共同被告。"))
        # the numbered items of the article stay in the article
        self.assertIn("\n（三）当事人对实现担保物权有实质性争议的，裁定驳回申请，并告知可以向仲裁机构申请仲裁。\n", t["第四十五条"])

    def test_part_heading_with_enumeration_comma(self):
        ch, t = chapters(ADMIN_LITIGATION), texts(ADMIN_LITIGATION)
        self.assertEqual(ch["第四十七条"], "四、证据")
        self.assertEqual(ch["第四十八条"], "五、期间、送达")
        self.assertTrue(t["第四十七条"].endswith("酌情确定赔偿数额。"))

    def test_source_missing_first_part(self):
        ch = chapters(OLD_CIVIL_PROCEDURE)
        self.assertIsNone(ch["第一条"])
        self.assertEqual(ch["第四十三条"], "二、回避")
        self.assertEqual(ch["第五十条"], "三、诉讼参加人")
        self.assertTrue(texts(OLD_CIVIL_PROCEDURE)["第二条"].endswith("海事、海商案件由海事法院管辖。"))

    def test_table_of_contents_is_not_a_heading(self):
        preamble, arts, _ = parse(CIVIL_PROCEDURE_CONTENTS)
        self.assertEqual([a.get("chapter") for a in arts], ["一、管辖", "二、回避"])
        self.assertIn("三、诉讼参加人", preamble)  # the contents stay in the preamble
        self.assertNotIn("一、管辖", preamble[-1:])

    def test_list_items_are_not_headings(self):
        ch, t = chapters(CENSUS), texts(CENSUS)
        self.assertEqual(ch, {"第六条": None, "第七条": None})
        self.assertTrue(t["第六条"].endswith("\n六、有常住户口、已外出一年以上的人数"))
        # even next to real part headings, the last item of a 一、二、 list does not become one
        doc = ADMIN_LITIGATION + "\n" + CENSUS.replace("第六条", "第四十九条").replace("第七条", "第五十条")
        ch, t = chapters(doc), texts(doc)
        self.assertEqual(ch["第四十九条"], "五、期间、送达")
        self.assertEqual(ch["第五十条"], "五、期间、送达")
        self.assertTrue(t["第四十九条"].endswith("\n六、有常住户口、已外出一年以上的人数"))

    def test_sub_part_needs_a_part(self):
        ch, t = chapters(INDUSTRY_STANDARDS), texts(INDUSTRY_STANDARDS)
        self.assertEqual(ch, {"第十六条": None, "第十七条": None})
        self.assertTrue(t["第十六条"].endswith("\n（一）强制性行业标准编号"))

    def test_fewer_than_two_parts_are_dropped(self):
        single = ADMIN_LITIGATION.replace("四、证据\n", "")
        self.assertEqual(set(chapters(single).values()), {None})
        self.assertTrue(texts(single)["第四十七条"].endswith("\n五、期间、送达"))

    def test_chapter_headings_switch_the_rule_off(self):
        ch = chapters("第一章　总则\n" + ADMIN_LITIGATION)
        self.assertEqual(set(ch.values()), {"第一章 总则"})

    def test_candidate_form(self):
        self.assertEqual(heading_candidate("　　四、附　则"), (1, 4, "四、附则"))
        self.assertEqual(heading_candidate("**一、关于一般规定**"), (1, 1, "一、关于一般规定"))
        self.assertEqual(heading_candidate("十二、执行\\"), (1, 12, "十二、执行"))
        self.assertIsNone(heading_candidate("（一）当事人对担保物权无实质性争议且实现担保物权条件已经成就的，应当裁定准许拍卖、变卖担保财产；"))
        self.assertIsNone(heading_candidate("一、" + "长" * 31))

    def test_leaked_headings(self):
        _, arts, _ = parse(ADMIN_LITIGATION.replace("四、证据\n", ""))
        self.assertEqual(leaked_headings({"articles": arts}), 1)
        self.assertEqual(leaked_headings({"articles": parse(ADMIN_LITIGATION)[1]}), 0)
        self.assertEqual(leaked_headings({"articles": parse(CENSUS)[1]}), 0)  # a list item, not a heading


# (chapter, first article under it) for the judicial interpretations with part headings, from the statutes/ tree.
GOLDEN = {
    ("最高人民法院关于适用《中华人民共和国民事诉讼法》的解释", "2022-04-01"): [
        ("一、管辖", "第一条"), ("二、回避", "第四十三条"), ("三、诉讼参加人", "第五十条"), ("四、证据", "第九十条"),
        ("五、期间和送达", "第一百二十五条"), ("六、调解", "第一百四十二条"), ("七、保全和先予执行", "第一百五十二条"),
        ("八、对妨害民事诉讼的强制措施", "第一百七十四条"), ("九、诉讼费用", "第一百九十四条"), ("十、第一审普通程序", "第二百零八条"),
        ("十一、简易程序", "第二百五十六条"), ("十二、简易程序中的小额诉讼", "第二百七十一条"), ("十三、公益诉讼", "第二百八十二条"),
        ("十四、第三人撤销之诉", "第二百九十条"), ("十五、执行异议之诉", "第三百零二条"), ("十六、第二审程序", "第三百一十五条"),
        ("十七、特别程序", "第三百四十一条"), ("十八、审判监督程序", "第三百七十三条"), ("十九、督促程序", "第四百二十五条"),
        ("二十、公示催告程序", "第四百四十二条"), ("二十一、执行程序", "第四百六十条"), ("二十二、涉外民事诉讼程序的特别规定", "第五百二十条"),
        ("二十三、附则", "第五百五十条")],
    ("最高人民法院关于民事诉讼证据的若干规定", "2019-12-25"): [
        ("一、当事人举证", "第一条"), ("二、证据的调查收集和保全", "第二十条"), ("三、举证时限与证据交换", "第四十九条"),
        ("四、质证", "第六十条"), ("五、证据的审核认定", "第八十五条"), ("六、其他", "第九十八条")],
    ("最高人民法院关于适用《中华人民共和国民法典》合同编通则若干问题的解释", "2023-12-04"): [
        ("一、一般规定", "第一条"), ("二、合同的订立", "第三条"), ("三、合同的效力", "第十一条"), ("四、合同的履行", "第二十六条"),
        ("五、合同的保全", "第三十三条"), ("六、合同的变更和转让", "第四十七条"), ("七、合同的权利义务终止", "第五十二条"),
        ("八、违约责任", "第五十九条"), ("九、附则", "第六十九条")],
    ("最高人民法院关于适用《中华人民共和国民法典》有关担保制度的解释", "2020-12-31"): [
        ("一、关于一般规定", "第一条"), ("二、关于保证合同", "第二十五条"),
        ("三、关于担保物权 / （一）担保合同与担保物权的效力", "第三十七条"), ("三、关于担保物权 / （二）不动产抵押", "第四十六条"),
        ("三、关于担保物权 / （三）动产与权利担保", "第五十三条"), ("四、关于非典型担保", "第六十三条"), ("五、附则", "第七十一条")],
    ("最高人民法院关于适用《中华人民共和国民法典》总则编若干问题的解释", "2022-02-24"): [
        ("一、一般规定", "第一条"), ("二、民事权利能力和民事行为能力", "第四条"), ("三、监护", "第六条"), ("四、宣告失踪和宣告死亡", "第十四条"),
        ("五、民事法律行为", "第十八条"), ("六、代理", "第二十五条"), ("七、民事责任", "第三十条"), ("八、诉讼时效", "第三十五条"),
        ("九、附则", "第三十九条")],
    ("最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（一）", "2020-12-29"): [
        ("一、一般规定", "第一条"), ("二、结婚", "第六条"), ("三、夫妻关系", "第二十三条"), ("四、父母子女关系", "第三十九条"),
        ("五、离婚", "第六十二条"), ("六、附则", "第九十一条")],
    ("最高人民法院关于适用《中华人民共和国民法典》继承编的解释（一）", "2020-12-29"): [
        ("一、一般规定", "第一条"), ("二、法定继承", "第十条"), ("三、遗嘱继承和遗赠", "第二十四条"), ("四、遗产的处理", "第三十条"),
        ("五、附则", "第四十五条")],
    ("最高人民法院关于适用《中华人民共和国民法典》时间效力的若干规定", "2020-12-29"): [
        ("一、一般规定", "第一条"), ("二、溯及适用的具体规定", "第六条"), ("三、衔接适用的具体规定", "第二十条"), ("四、附则", "第二十八条")],
    ("最高人民法院关于适用《中华人民共和国行政诉讼法》的解释", "2018-02-06"): [
        ("一、受案范围", "第一条"), ("二、管辖", "第三条"), ("三、诉讼参加人", "第十二条"), ("四、证据", "第三十四条"),
        ("五、期间、送达", "第四十八条"), ("六、起诉与受理", "第五十三条"), ("七、审理与判决", "第七十一条"),
        ("八、行政机关负责人出庭应诉", "第一百二十八条"), ("九、复议机关作共同被告", "第一百三十三条"),
        ("十、相关民事争议的一并审理", "第一百三十七条"), ("十一、规范性文件的一并审查", "第一百四十五条"), ("十二、执行", "第一百五十二条"),
        ("十三、附则", "第一百六十二条")],
}


# lean-cn-law/cn-law-files: 中央单位政府集中采购管理实施办法 (2007), excerpt with its generated source line
PROCUREMENT = """\
---
文献编号: "CN-GFXW-中央单位政府集中采购管理实施办法"
名称: "中央单位政府集中采购管理实施办法"
类别: "规范性文件"
版本编号: "CN-GFXW-中央单位政府集中采购管理实施办法@2007-01-10"
版本: "2007-01-10"
来源: "https://www.mof.gov.cn/example.htm"
获取方式: "官方原文"
---

# 中央单位政府集中采购管理实施办法

> [官方原文](<https://www.mof.gov.cn/example.htm>) <!-- source -->

## 第一章 总则

### 第一条

为了加强中央单位政府集中采购管理，制定本办法。

### 第二条

中央单位实施纳入政府集中采购范围的采购活动，适用本办法。

<!-- 待核：原因 -->
政府集中采购范围，按照国务院公布的目录及标准执行。
"""


class CnLawFiles(unittest.TestCase):
    def test_heading_style_articles(self):
        fm, body = cn_law_files.front_matter(PROCUREMENT)
        preamble, articles, appendix = split_articles(cn_law_files.body_lines(body, fm["名称"]))
        self.assertEqual((preamble, appendix), ([], []))
        self.assertEqual([a["label"] for a in articles], ["第一条", "第二条"])
        self.assertEqual(articles[0]["text"], "第一条 为了加强中央单位政府集中采购管理，制定本办法。")
        self.assertTrue(articles[1]["text"].endswith("\n政府集中采购范围，按照国务院公布的目录及标准执行。"))
        self.assertEqual(articles[1]["chapter"], "第一章 总则")
        self.assertEqual(cn_law_files.official_url(fm), "https://www.mof.gov.cn/example.htm")

    def test_identity(self):
        flk = "2c909fdd678bf17901678bf800a708a7"
        self.assertEqual(cn_law_files.identity({"上游编号": flk}), ("flk-" + flk, flk))
        self.assertEqual(cn_law_files.identity({"上游编号": "flk-" + flk}), ("flk-" + flk, flk))
        self.assertEqual(cn_law_files.identity({"来源": f"https://flk.npc.gov.cn/detail?id={flk}"}), ("flk-" + flk, flk))
        uid, database = cn_law_files.identity({"版本编号": "CN-BMGZ-例@2020-01-01"})
        self.assertTrue(uid.startswith("cnlaw-")); self.assertIsNone(database)

    def test_word_list_numbers(self):
        lines = ["第一章 总则"] + [f"{n}.   第{n}项内容" for n in range(1, 13)]
        reference = "".join(f"第{cn_law_files.to_cn(n)}条内容" for n in range(1, 13))
        fixed = cn_law_files.renumbered(lines, reference)
        self.assertEqual(fixed[12], "第十二条　第12项内容")
        self.assertIsNone(cn_law_files.renumbered(lines, "没有条号"))  # an ordinary list stays a list


class GoldenHeadings(unittest.TestCase):
    def test_tree(self):
        with open(os.path.join(REPO, "statutes", "index.json"), encoding="utf-8") as f: index = json.load(f)["statutes"]
        for (title, published), want in GOLDEN.items():
            with self.subTest(title=title):
                found = [m for m in index if m["title"] == title and m["publishedOn"] == published]
                self.assertEqual(len(found), 1)
                with open(os.path.join(REPO, found[0]["file"]), encoding="utf-8") as f: doc = json.load(f)
                got = []
                for a in doc["articles"]:
                    if a.get("chapter") and (not got or got[-1][0] != a["chapter"]): got.append((a["chapter"], a["label"]))
                self.assertEqual(got, want)
                self.assertTrue(all(a.get("chapter") for a in doc["articles"]))
                self.assertEqual(leaked_headings(doc), 0)


class Repeals(unittest.TestCase):
    def test_whole_documents(self):
        for text, want in (
            ("第三十三条　本条例自发布之日起施行。1993年4月12日国务院发布的《国有企业职工待业保险规定》同时废止。", ["国有企业职工待业保险规定"]),
            ("1994年7月1日浙江省第八届人民代表大会常务委员会通过的《浙江省蔬菜基地建设保护条例》、《浙江省基本农田保护条例》同时废止。", ["浙江省蔬菜基地建设保护条例", "浙江省基本农田保护条例"]),
            ("根据《关于修改部分法规的决定》修正的《广西壮族自治区防震减灾条例》同时废止", ["广西壮族自治区防震减灾条例"]),
            ("《北京市关于游行示威的若干暂行规定》自本办法施行之日起即行废止。", ["北京市关于游行示威的若干暂行规定"]),
            ("《福建省实施〈中华人民共和国土地管理法〉办法》同时废止", ["福建省实施〈中华人民共和国土地管理法〉办法"]),
        ): self.assertEqual(repeals.repealed_titles(text), want)

    def test_parts_of_documents_do_not_count(self):
        for text in ("《甲办法》第三条同时废止。", "《甲办法》中有关收费的规定同时废止。", "《甲办法》与本办法不一致的，同时废止。", "依照《甲办法》作出的决定不同时废止。"):
            self.assertEqual(repeals.repealed_titles(text), [])

    def test_lists(self):
        for text in ("《甲目录》鼓励类和2017年发布的《乙目录》同时废止。", "现将修订后的《甲目录》予以公布，自2016年10月8日起施行，《乙目录》同时废止。", "公布《甲目录》，自2016年10月8日起施行，《乙目录》同时废止。"):
            self.assertEqual(repeals.repealed_titles(text), ["乙目录"])
        self.assertEqual(repeals.repealed_titles("《甲办法》（93）财会协字第122号、《丙办法》（财会[2003]34号）和1994年7月1日通过的《乙办法》同时废止。"), ["甲办法", "丙办法", "乙办法"])
        self.assertEqual(repeals.repealed_titles("1990年发布的《甲规定》和2003年6月16日起施行的《乙规定》同时废止。"), ["甲规定", "乙规定"])

    def test_decisions(self):
        self.assertEqual(repeals.decided_titles("某市人民代表大会常务委员会关于废止《甲条例》的决定", ["决定废止《甲条例》、《乙条例》。", "废止《丙条例》第三条。"]), ["甲条例", "乙条例"])

    def test_ends_the_last_version(self):
        old = {"id": "a", "title": "甲办法", "region": "上海", "level": "地方政府规章", "publishedOn": "2001-01-01", "effectiveFrom": "2001-02-01", "effectiveFromBasis": "stated", "structure": "articles"}
        new = {**old, "id": "b", "title": "甲乙条例", "publishedOn": "2010-01-01", "effectiveFrom": "2010-03-01", "articles": [{"label": "第九条", "text": "《甲办法》同时废止。"}]}
        elsewhere = {**old, "id": "c", "region": "广东"}
        rows = [old, new, elsewhere]
        for r in rows: r["_name"] = name_key(r["title"])
        versions.apply_repeal_clauses(versions.build_chains(rows, lambda r: False), repeals.find(rows, name_key))
        self.assertEqual((old["effectiveTo"], old["repealedBy"]), ("2010-03-01", "《甲乙条例》第九条"))
        self.assertNotIn("effectiveTo", elsewhere)

    def ended(self, *texts, copies=1, **new):
        base = {"title": "甲办法", "level": "行政法规", "publishedOn": "1996-01-01", "effectiveFrom": "1996-01-01", "effectiveFromBasis": "stated", "structure": "articles"}
        olds = [{**base, "id": f"old{i}"} for i in range(copies)]
        rows = olds + [{**base, "id": "new", "title": "乙条例", "publishedOn": "2011-10-29", "effectiveFrom": "2012-01-01", **new}]
        for r in rows: r["_name"] = name_key(r["title"])
        versions.apply_repeal_clauses(versions.build_chains(rows, lambda r: False), repeals.find(rows, name_key))
        return [r.get("effectiveTo") for r in olds]

    def test_amended_edition_repeats_the_clause(self):
        dated, undated = [{"label": "第九条", "text": f"本条例自{day}起施行，《甲办法》同时废止。"} for day in ("2004年1月1日", "公布之日")]
        self.assertEqual(self.ended(articles=[dated], preamble=["（2003年通过　2011年修正）"]), ["2004-01-01"])
        self.assertEqual(self.ended(articles=[undated], preamble=["（2003年通过　2011年修正）"]), [None])
        self.assertEqual(self.ended(articles=[undated]), ["2012-01-01"])

    def test_unnumbered_edition_ends_its_predecessor(self):
        base = {"title": "定价目录", "level": "规范性文件", "effectiveFromBasis": "stated", "structure": "unnumbered"}
        rows = [{**base, "id": str(y), "publishedOn": f"{y}-03-13", "effectiveFrom": f"{y}-05-01", "paragraphs": ["本目录自2020年5月1日起施行，2015年公布的《定价目录》同时废止。"] if y == 2020 else []} for y in (2010, 2015, 2020)]
        for r in rows: r["_name"] = name_key(r["title"])
        versions.apply_repeal_clauses(versions.build_chains(rows, lambda r: False), repeals.find(rows, name_key))
        self.assertEqual([r.get("effectiveTo") for r in rows], [None, "2020-05-01", None])

    def test_paragraphs_and_copies(self):
        self.assertEqual(self.ended(copies=2, structure="unnumbered", paragraphs=["本通知自印发之日起施行，《甲办法》同时废止。"]), ["2012-01-01"] * 2)


class Sorting(unittest.TestCase):
    def test_title_marks(self):
        self.assertEqual(cn_law_files.clean_title("关于试点工作的决定（失效）"), ("关于试点工作的决定", True))
        self.assertEqual(cn_law_files.clean_title("产业目录（2021年版）"), ("产业目录（2021年版）", False))

    def test_city(self):
        for office, want in (("广东省深圳市人民代表大会常务委员会", "深圳市"), ("深圳市人民政府", "深圳市"), ("广东省人民代表大会常务委员会", None), ("上海市人民政府", None),
                             ("红河哈尼族彝族自治州人民代表大会", "红河哈尼族彝族自治州"), ("内蒙古自治区人民政府", None)):
            self.assertEqual(cn_law_files.city(office, "某省"), want)
        self.assertIsNone(cn_law_files.city("国务院", None))


if __name__ == "__main__":
    unittest.main()
