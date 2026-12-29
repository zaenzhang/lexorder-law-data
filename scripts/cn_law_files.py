"""Reader for lean-cn-law/cn-law-files, the primary source of statutes for mainland China.

Every version of a document is one Markdown file, corpus/<类别>/…/versions/<date>.md: Chinese front matter
(one key per line, JSON values), the title, a source line and the text. Fields and their meaning are
described in that repository's corpus/README.md. Only the Python standard library is used.
"""
import hashlib, json, os, re
from cn_text import ART, NUM, name_key

FRONT = re.compile(r"---\n(.*?)\n---\n", re.S)
COMMENT = re.compile(r"<!--.*?-->", re.S)
SOURCE_LINE = re.compile(r"^> .*<!-- source -->\s*$", re.M)  # written by that repository's index script
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
ARTICLE_HEADING = re.compile(r"^#{1,6}\s*(第[^\s　]{1,12}条(?:之[一二三四五六七八九十]+)?)\s*$")
FLK_ID = re.compile(r"[0-9a-f]{32}")
OWN_ID = re.compile(r"(?:flk|lawrefbook|lawsdata)-[0-9A-Za-z-]+")
TIGHT_HEADING = re.compile(rf"^([#\s]*第[{NUM}]+(?:分编|编|章|节))([^\s，。；：、,;:（(]{1,25})$")  # "第一章总则"
LIST_ITEM = re.compile(r"^(\d{1,3})\s*[.．、]\s*(\S.*)$", re.S)
VALIDITY = {"有效": "有效", "已修改": "已修改", "已废止": "已废止", "尚未生效": "尚未生效"}
DAY = re.compile(r"\d{4}-\d{2}-\d{2}$")
OFFICIAL = "官方原文"


def front_matter(text):
    m = FRONT.match(text)
    if not m: return None, text
    out = {}
    for line in m.group(1).split("\n"):
        key, sep, value = line.partition(": ")
        if not sep: continue
        try: out[key] = json.loads(value)
        except ValueError: out[key] = value
    return out, text[m.end():]


def body_lines(body, title):
    """Text lines without the title, the generated source line, comments and pictures. "### 第一条" and the
    paragraph after it become one line, the way the other sources write an article."""
    lines, pending, started = [], None, False
    for raw in IMAGE.sub("", COMMENT.sub("", SOURCE_LINE.sub("", body, count=1))).split("\n"):
        line = raw.strip(" \t　")
        if not line: continue
        if not started:
            if line.startswith("# ") and name_key(line[2:]) == name_key(title): continue
        started = True
        m = ARTICLE_HEADING.match(line)
        if m:
            if pending: lines.append(pending)
            pending = m.group(1); continue
        if pending:
            if line.startswith("#") or ART.match(line): lines.append(pending); lines.append(line)
            else: lines.append(f"{pending}　{line}")
            pending = None; continue
        lines.append(TIGHT_HEADING.sub(r"\1　\2", line))
    if pending: lines.append(pending)
    return lines


def renumbered(lines, reference):
    """Word lists that numbered the articles automatically come out as "1. …", "2. …". Written back as
    第N条 when they count 1, 2, 3 … without a gap and the other copy of the same edition (reference, plain
    text) starts its articles that way: it has 第一条 to 第十条 (or all, when there are fewer). None otherwise."""
    out, last = [], 0
    for line in lines:
        m = LIST_ITEM.match(line)
        if m and int(m.group(1)) == last + 1:
            last += 1; out.append(f"第{to_cn(last)}条　{m.group(2)}")
        else: out.append(line)
    if last < 5: return None
    plain = re.sub(r"\s", "", reference)
    return out if all(f"第{to_cn(n)}条" in plain for n in range(1, min(last, 10) + 1)) else None


def to_cn(n):
    d = "零一二三四五六七八九"
    if n < 10: return d[n]
    if n < 20: return "十" + (d[n % 10] if n % 10 else "")
    if n < 100: return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    rest = n % 100
    return d[n // 100] + "百" + ("" if not rest else ("零" + d[rest] if rest < 10 else (d[rest // 10] + "十" + (d[rest % 10] if rest % 10 else ""))))


def identity(fm):
    """(id used in the packs, id in the national database or None). Documents that came to cn-law-files from
    a source this repository already used keep the id they had, so saved references stay valid."""
    upstream = fm.get("上游编号") or ""
    if FLK_ID.fullmatch(upstream): return "flk-" + upstream, upstream
    if OWN_ID.fullmatch(upstream): return upstream, upstream[4:] if upstream.startswith("flk-") else None
    link = re.search(r"flk\.npc\.gov\.cn/detail\S*?[?&]id=([0-9a-f]{32})", f"{fm.get('来源', '')} {fm.get('数据库链接', '')}")
    if link: return "flk-" + link.group(1), link.group(1)
    return "cnlaw-" + hashlib.sha256(fm["版本编号"].encode()).hexdigest()[:24], None


def day(value):
    return value if isinstance(value, str) and DAY.match(value) else None


def official_url(fm):
    if fm.get("获取方式") == OFFICIAL and str(fm.get("来源", "")).startswith("http"): return fm["来源"]
    link = str(fm.get("官网链接") or fm.get("数据库链接") or "")
    return link if link.startswith("http") else None


def validity(fm):
    return next((VALIDITY[p] for p in str(fm.get("包内路径", "")).split("/") if p in VALIDITY), None)


def documents(root):
    """(path relative to the repository, front matter, text) of every version, in path order."""
    corpus = os.path.join(root, "corpus")
    for folder, dirs, files in os.walk(corpus):
        dirs.sort()
        if os.path.basename(folder) != "versions": continue
        for name in sorted(files):
            if not name.endswith(".md"): continue
            path = os.path.join(folder, name)
            fm, body = front_matter(open(path, encoding="utf-8").read().replace("\r\n", "\n"))
            if fm: yield "/".join(os.path.relpath(path, root).split(os.sep)), fm, body


MARKS = re.compile(r"^[（(]已记录[）)]|[（(](?:已?失效|已?废止)[）)]$")
CITY_OFFICE = re.compile(r"^(?:.{2,8}?(?:省|自治区))?([^省]{1,14}?(?:自治州|自治县|自治旗|地区|市|盟|州|县))(?:人民|第[一二三四五六七八九十]+届|革命)")
MUNICIPALITIES = ("北京市", "上海市", "天津市", "重庆市")


def clean_title(title):
    """(title without the marks a compiler added, whether a mark says it is no longer in force)."""
    return MARKS.sub("", title), bool(re.search(r"[（(](?:已?失效|已?废止)[）)]$", title))


def local_kind(title):
    """Kinds of local regulations that may depart from national law."""
    if title.endswith("自治条例"): return "自治条例"
    if re.match(r"[^《]{2,6}经济特区", title): return "经济特区法规"
    return None


def city(office, region):
    """City, prefecture or autonomous county whose organ made a local document; None for the province's own."""
    m = CITY_OFFICE.match(office or "") if region else None
    return m.group(1) if m and m.group(1) not in MUNICIPALITIES else None
