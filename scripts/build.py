#!/usr/bin/env python3
"""Build lexorder-law-data from the pinned upstream sources.

Usage: build.py --sources <dir> --repo <dir> --dist <dir> --version <YYYY.MM.DD> [--no-tree]
                [--first-release] [--verify-catalog <catalog.json>]

<sources> holds one checkout per entry of sources.lock.json, named by its id
(see scripts/fetch_sources.sh). The build writes
  * the readable tree in the repository (statutes/ for national documents, cases/, reference/)
  * the release packs, catalog.json and quality.json in <dist>
Each pack's updatedIn compares its contentSha256 with the catalog.json of the last released tag (git tags
must be fetched). A release build passes --verify-catalog with the committed catalog.json instead: every
pack must have the digest written there, and its updatedIn is kept.
Only the Python standard library is used.
"""
from datetime import date
import argparse, base64, gzip, hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys, tarfile, urllib.parse
import practice, packinfo, quality, versions
from cn_text import NUM, cn2int, effective, leaked_headings, name_key, split_articles

ap = argparse.ArgumentParser()
ap.add_argument("--sources", required=True); ap.add_argument("--repo", required=True)
ap.add_argument("--dist", required=True); ap.add_argument("--version", required=True)
ap.add_argument("--no-tree", action="store_true", help="only build the release packs")
ap.add_argument("--first-release", action="store_true", help="no earlier release tag exists; every pack is new")
ap.add_argument("--verify-catalog", help="committed catalog.json whose contentSha256 values the packs must match")
args = ap.parse_args()
SRC, REPO, DIST, VERSION = args.sources, args.repo, args.dist, args.version
LOCK = {s["id"]: s for s in json.load(open(os.path.join(REPO, "sources.lock.json"), encoding="utf-8"))["sources"]}
RELEASE_URL = f"https://github.com/zaenzhang/lexorder-law-data/releases/download/v{VERSION}/"
if args.verify_catalog:
    COMMITTED = json.load(open(args.verify_catalog, encoding="utf-8"))
    PREVIOUS = None
else:
    COMMITTED = None
    PREVIOUS = packinfo.require_previous(REPO, VERSION, args.first_release)[1]  # fail early, before the long build

# ------------------------------------------------------------------ helpers
BAD = re.compile(r'[\\/:*?"<>|\r\n\t]')
def safe(name, limit=60):
    name = BAD.sub("_", name).strip(" .")
    return name if len(name) <= limit else name[:limit] + "~" + hashlib.sha1(name.encode()).hexdigest()[:6]

def write_json(path, value, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=indent); f.write("\n")

def blob_url(source_id, path):
    s = LOCK[source_id]
    return f"{s['repository']}/blob/{s['commit']}/{urllib.parse.quote(path)}"

# ------------------------------------------------------------------ regions
REGION_CODES = {"北京": "11", "天津": "12", "河北": "13", "山西": "14", "内蒙古": "15", "辽宁": "21", "吉林": "22", "黑龙江": "23",
                "上海": "31", "江苏": "32", "浙江": "33", "安徽": "34", "福建": "35", "江西": "36", "山东": "37", "河南": "41",
                "湖北": "42", "湖南": "43", "广东": "44", "广西": "45", "海南": "46", "重庆": "50", "四川": "51", "贵州": "52",
                "云南": "53", "西藏": "54", "陕西": "61", "甘肃": "62", "青海": "63", "宁夏": "64", "新疆": "65"}
CODE_REGION = {v: k for k, v in REGION_CODES.items()}
div = os.path.join(SRC, "cn-divisions", "dist")
PROVINCES = json.load(open(os.path.join(div, "provinces.json"), encoding="utf-8"))
CITIES = json.load(open(os.path.join(div, "cities.json"), encoding="utf-8"))
AREAS = json.load(open(os.path.join(div, "areas.json"), encoding="utf-8"))
PLACES = {}
for a in AREAS:
    if len(a["name"]) >= 3: PLACES.setdefault(a["name"], a["provinceCode"])
for c in CITIES:
    if c["name"] not in ("市辖区", "县", "省直辖县级行政区划", "自治区直辖县级行政区划"):
        PLACES[c["name"]] = c["provinceCode"]
        if c["name"].endswith("市") and len(c["name"]) >= 3: PLACES[c["name"][:-1]] = c["provinceCode"]
PLACE_NAMES = sorted(PLACES, key=len, reverse=True)

def detect_region(*texts):
    for t in texts:
        for short, code in REGION_CODES.items():
            if t.startswith(short): return short
    for t in texts:
        for n in PLACE_NAMES:
            if t.startswith(n) and PLACES[n] in CODE_REGION: return CODE_REGION[PLACES[n]]
    for t in texts:
        for n in PLACE_NAMES:
            if len(n) >= 3 and n in t[:40] and PLACES[n] in CODE_REGION: return CODE_REGION[PLACES[n]]
    return None

NATIONAL_OFFICE = re.compile(r"^(全国人民代表大会|全国人大|国务院|最高人民|中央军事委员会|国家监察委员会|中华人民共和国|国家|中央|中共中央)")

# ------------------------------------------------------------------ statutes
statutes, by_key, titles, ids, dates = [], set(), set(), set(), {}
stats = {"sources": {}, "unnumbered": 0}

def add_statute(source_id, uid, title, level, published, stated_eff, lines, *, branch=None, issuer=None, region=None,
                office=None, doc_type=None, doc_number=None, validity=None, official_url=None, source_path=None,
                force_unnumbered=False, extra=None, repealed_on=None):
    title = title.strip()
    preamble, articles, appendix = ([], [], []) if force_unnumbered else split_articles(lines)
    doc = {"schemaVersion": 2, "id": uid, "title": title, "shortName": re.sub(r"^中华人民共和国", "", title),
           "citationTitle": f"《{title}》", "level": level}
    n = 2
    while doc["id"] in ids: doc["id"] = f"{uid}-{n}"; n += 1
    ids.add(doc["id"])
    for k, v in (("branch", branch), ("issuer", issuer), ("region", region), ("regionCode", REGION_CODES.get(region or "")),
                 ("office", office), ("docType", doc_type), ("docNumber", doc_number)):
        if v: doc[k] = v
    doc["publishedOn"] = published
    if articles:
        eff, basis = effective(published, stated_eff, "\n".join(a["text"] for a in articles[-3:]))
        doc.update(effectiveFrom=eff, effectiveFromBasis=basis, structure="articles")
    else:
        body = [re.sub(r"^[#>\s　]+", "", l).strip() for l in lines]
        body = [l for l in body if l]
        if not body: return None
        eff, basis = effective(published, stated_eff, "\n".join(body))
        doc.update(effectiveFrom=eff, effectiveFromBasis=basis, structure="unnumbered")
        stats["unnumbered"] += 1
    if repealed_on: doc.update(effectiveTo=repealed_on, effectiveToBasis="source")
    if validity: doc["validity"] = validity
    if official_url: doc["officialUrl"] = official_url
    doc.update(sourceId=source_id, sourceCommit=LOCK[source_id]["commit"] if source_id in LOCK else None, status="community")
    if source_path: doc.update(sourcePath=source_path, sourceUrl=blob_url(source_id, source_path))
    if extra: doc.update(extra)
    if articles:
        if preamble: doc["preamble"] = preamble
        doc["articles"] = articles
        if appendix: doc["appendix"] = appendix
    else:
        doc["paragraphs"] = body
    statutes.append(doc); by_key.add((name_key(title), published)); titles.add(name_key(title))
    dates.setdefault(name_key(title), []).append(published)
    stats["sources"][source_id] = stats["sources"].get(source_id, 0) + 1
    return doc

# branch (法律部门) lookup for laws, from LawRefBook folders and laws-data's legal_domain
LAW_BRANCHES = {"宪法": "宪法", "宪法相关法": "宪法相关法", "民法典": "民法商法", "民法商法": "民法商法", "行政法": "行政法",
                "经济法": "经济法", "社会法": "社会法", "刑法": "刑法", "诉讼与非诉讼程序法": "诉讼与非诉讼程序法", "生态环境法": "行政法"}
branch_of = {}
for x in json.load(open(os.path.join(SRC, "laws-data", "law_index.json"), encoding="utf-8")):
    if x["category"] in ("法律", "宪法", "修正案") and x["legal_domain"] in LAW_BRANCHES:
        branch_of[name_key(re.sub(r"（[^）]*(修正|修订|文本)[^）]*）$", "", x["title"]))] = LAW_BRANCHES[x["legal_domain"]]
laws_root = os.path.join(SRC, "lawrefbook")
for top, branch in LAW_BRANCHES.items():
    d = os.path.join(laws_root, top)
    if not os.path.isdir(d): continue
    for fn in os.listdir(d):
        if fn.endswith(".md") and fn != "_index.md":
            branch_of[name_key(re.sub(r"\(\d{4}-\d{2}-\d{2}\)\.md$|\.md$", "", fn))] = branch
def law_branch(title):
    k = name_key(re.sub(r"（[^）]*\d{4}[^）]*）$", "", title))
    if k in branch_of: return branch_of[k]
    if "修正案" in title and "刑法" in title: return "刑法"
    if "宪法" in title: return "宪法"
    return "未归类"

# 1) whthomas/china-laws: the national database (flk.npc.gov.cn) plus NDRC / MOFCOM rules
root = os.path.join(SRC, "china-laws", "markdown")
VALID = {"有效": "有效", "已修改": "已修改", "已废止": "已废止", "尚未生效": "尚未生效"}
DAY = re.compile(r"\d{4}-\d{2}-\d{2}$")
source_titles, repealed_by = {}, []  # china-laws id -> title; (row, id of the repealing document)
for dirpath, _, files in sorted(os.walk(root)):
    for fn in sorted(files):
        if not fn.endswith(".md"): continue
        rel = "/".join(os.path.relpath(os.path.join(dirpath, fn), os.path.dirname(root)).split(os.sep))
        text = open(os.path.join(dirpath, fn), encoding="utf-8").read().replace("\r\n", "\n")
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not m: continue
        fm = dict(re.findall(r'^(\w+): "(.*)"$', m.group(1), re.M))
        title, typ, office = fm.get("title", fn[:-3]), fm.get("type", ""), fm.get("office", "")
        published = (fm.get("publish") or "")[:10]
        if not re.match(r"\d{4}-\d{2}-\d{2}$", published): continue
        lines = text[m.end():].split("\n")
        lines = [l for l in lines if not (l.startswith("# ") and name_key(l[2:]) == name_key(title))]
        try: uid = "flk-" + base64.b64decode(urllib.parse.unquote(fm["id"])).decode("ascii")[:32]
        except Exception: uid = "chinalaws-" + hashlib.sha256(rel.encode()).hexdigest()[:24]
        if not re.match(r"^flk-[0-9a-f]{8,}$", uid): uid = "chinalaws-" + hashlib.sha256(rel.encode()).hexdigest()[:24]
        level, branch, issuer, region = typ, None, None, None
        if typ in ("宪法", "法律"): level, branch = "法律", ("宪法" if typ == "宪法" else law_branch(title))
        elif typ == "部门规章": issuer = office
        elif typ == "地方性法规":
            folder = rel.split("/")[2] if rel.count("/") >= 3 else ""
            region = next((s for s in REGION_CODES if folder.startswith(s)), None) or detect_region(office, title) or "未识别"
        elif typ in ("修改、废止的决定", "法规性决定", "有关法律问题和重大问题的决定", "未分类"):
            if NATIONAL_OFFICE.match(office or "全国") and not detect_region(office):
                level, branch = ("法律", typ) if "全国人" in (office or "全国人") else ("行政法规", None)
            else:
                level, region = "地方性法规", detect_region(office, title) or "未识别"
        if fm.get("id"): source_titles[fm["id"]] = title
        repealed_on = (fm.get("repealed_date") or "")[:10]
        doc = add_statute("china-laws", uid, title, level, published, (fm.get("effective_date") or "")[:10] or None, lines,
                          branch=branch, issuer=issuer, region=region, office=office, doc_type=typ,
                          validity=VALID.get(fm.get("status", "")), official_url=fm.get("url") or None, source_path=rel,
                          force_unnumbered=typ == "修改、废止的决定", repealed_on=repealed_on if DAY.match(repealed_on) else None)
        if doc and doc.get("effectiveTo") and fm.get("repealed_by"): repealed_by.append((doc, fm["repealed_by"]))
for doc, by in repealed_by:
    doc["repealedBy"] = f"《{source_titles[by]}》" if by in source_titles else by

# 2) LawRefBook/Laws: department rules and whatever the national database copy lacks
LAWS_LEVEL = {"行政法规": "行政法规", "司法解释": "司法解释", "部门规章": "部门规章", "法律解释": "法律解释", **{k: "法律" for k in LAW_BRANCHES},
              "有关法律问题和重大问题的决定": "法律"}
for top, level in LAWS_LEVEL.items():
    for dirpath, _, files in sorted(os.walk(os.path.join(laws_root, top))):
        for fn in sorted(files):
            d = re.search(r"\((\d{4}-\d{2}-\d{2})\)\.md$", fn)
            if not d: continue
            rel = "/".join(os.path.relpath(os.path.join(dirpath, fn), laws_root).split(os.sep))
            text = open(os.path.join(dirpath, fn), encoding="utf-8").read().replace("\r\n", "\n")
            head, _, body = text.partition("<!-- INFO END -->")
            hl = [l.strip() for l in head.split("\n") if l.strip()]
            title = next((l[2:].strip() for l in hl if l.startswith("# ")), fn[:d.start()])
            key = name_key(title)
            if (key, d.group(1)) in by_key: continue
            day = date.fromisoformat(d.group(1))  # the same edition is sometimes dated a few days apart in the two sources
            if any(abs((day - date.fromisoformat(p)).days) <= 7 for p in dates.get(key, ())): continue
            parts = rel.split("/")
            add_statute("lawrefbook", "lawrefbook-" + hashlib.sha256(rel.encode()).hexdigest()[:24], title, level, d.group(1), None,
                        body.split("\n"), branch=(LAW_BRANCHES.get(top) or top) if level == "法律" else None,
                        issuer=parts[1] if level == "部门规章" and len(parts) > 2 else None, source_path=rel,
                        extra={"header": [l for l in hl if not l.startswith("# ")]} if len(hl) > 1 else None)

# 3) 13098806890/laws-data: judicial interpretations and other documents still missing, then gazette judicial documents
ld = os.path.join(SRC, "laws-data")
for cat in sorted(os.listdir(os.path.join(ld, "json"))):
    for fn in sorted(os.listdir(os.path.join(ld, "json", cat))):
        x = json.load(open(os.path.join(ld, "json", cat, fn), encoding="utf-8"))
        title, published = x.get("title", ""), x.get("pub_date", "")
        if not title or not re.match(r"\d{4}-\d{2}-\d{2}$", published) or name_key(title) in titles: continue
        if name_key(re.sub(r"（[^）]*(修正|修订|文本)[^）]*）$", "", title)) in titles: continue
        lines = []
        for ch in x.get("chapters", []):
            if ch.get("title") and ch["title"] != "正文": lines.append(ch["title"])
            for a in ch.get("articles", []): lines += a.get("content", "").split("\n")
            for s in ch.get("sections", []):
                if s.get("title"): lines.append(s["title"])
                for a in s.get("articles", []): lines += a.get("content", "").split("\n")
        if not lines: lines = [x.get("promulgation_info", "")]
        level = {"修正案": "法律", "宪法": "法律", "有关法律问题和重大问题的决定（部分）": "法律"}.get(x["category"], x["category"])
        add_statute("laws-data", f"lawsdata-{x['law_id']}", title, level, published, x.get("effective_date") or None, lines,
                    branch=LAW_BRANCHES.get(x.get("legal_domain")) if level == "法律" else None, office=x.get("issuing_org") or None,
                    doc_number=x.get("doc_number") or None, source_path=f"json/{cat}/{fn}")
gz = os.path.join(ld, "最高人民法院公报", "司法文件")
for fn in sorted(os.listdir(gz)):
    x = json.load(open(os.path.join(gz, fn), encoding="utf-8"))
    title, published = x.get("title", ""), x.get("pub_date", "")
    if not title or not re.match(r"\d{4}-\d{2}-\d{2}$", published or "") or name_key(title) in titles: continue
    add_statute("laws-data", "lawsdata-gongbao-" + hashlib.sha256(fn.encode()).hexdigest()[:20], title, "司法文件", published,
                x.get("effective_date") or None, x.get("content", "").split("\n"), office="最高人民法院",
                doc_number=x.get("doc_number") or None, official_url=x.get("url") or None, source_path=f"最高人民法院公报/司法文件/{fn}",
                extra={"gazetteIssue": x.get("issue")})

# 4) Lexorder's own historical versions (extra/statutes in this repository)
extra_dir = os.path.join(REPO, "extra", "statutes")
for fn in sorted(os.listdir(extra_dir)):
    x = json.load(open(os.path.join(extra_dir, fn), encoding="utf-8"))
    if (name_key(x["title"]), x["publishedOn"]) in by_key: continue
    doc = {"schemaVersion": 2, "id": "lexorder-" + x["id"], "title": x["title"], "shortName": x.get("shortName"),
           "citationTitle": x.get("citationTitle"), "level": "法律", "branch": law_branch(x["title"]), "office": x.get("publisher"),
           "publishedOn": x["publishedOn"], "effectiveFrom": x["effectiveFrom"], "effectiveFromBasis": "stated"}
    if x.get("effectiveTo"): doc.update(effectiveTo=x["effectiveTo"], effectiveToBasis="curated")
    doc.update(validity="已修改", structure="articles", officialUrl=x.get("sourceUrl"), sourceId="lexorder", status=x.get("status", "draft"),
               sourcePath=f"extra/statutes/{fn}")
    if x.get("headingsSource"): doc["headingsSource"] = x["headingsSource"]  # where chapter headings of an old text were taken from
    doc["articles"] = [{k: a[k] for k in ("number", "subNumber", "label", "text", "chapter") if a.get(k)} for a in x["articles"]]
    statutes.append(doc); stats["sources"]["lexorder"] = stats["sources"].get("lexorder", 0) + 1

# 5) version chains and validity dates: curated dates, consolidated texts, repeals, next versions (docs/schema.md)
for s in statutes: s["_name"] = name_key(s["title"])
curated_dir = os.path.join(REPO, "jurisdictions", "cn-mainland", "statutes")
curated = []
for fn in sorted(os.listdir(curated_dir)):
    if not fn.endswith(".json") or fn == "index.json": continue
    x = json.load(open(os.path.join(curated_dir, fn), encoding="utf-8"))
    curated.append({"_name": name_key(x["title"]), "publishedOn": x["publishedOn"], "effectiveFrom": x["effectiveFrom"], "effectiveTo": x.get("effectiveTo"),
                    "versionKind": x.get("versionKind"), "file": f"jurisdictions/cn-mainland/statutes/{fn}"})
date_stats = {"curated": versions.apply_curated(statutes, curated)}
# Amending or repealing decisions and documents without numbered articles are not versions of anything.
chains = versions.build_chains(statutes, lambda s: s["structure"] != "articles" or s.get("docType") == "修改、废止的决定")
date_stats["consolidatedText"] = len(versions.fix_consolidated(chains))
# A retroactive commencement date is plausible for judicial interpretations, judicial documents and rules.
date_stats["inherited"] = len(versions.mark_inherited(chains, {"法律", "法律解释", "行政法规", "监察法规", "地方性法规"}))
repeals = []
for group in json.load(open(os.path.join(REPO, "extra", "repeals.json"), encoding="utf-8"))["repeals"]:
    for title in group["documents"]:
        repeals.append({"title": title, "_name": name_key(title), "region": group.get("region"), "effectiveTo": group["effectiveTo"], "repealedBy": group["repealedBy"]})
date_stats["repeal"] = len(versions.apply_repeals(chains, repeals))
date_stats["nextVersion"] = len(versions.assign_next_version(chains))
versions.check(statutes)
DATE_FIELDS = ("originalEffectiveFrom", "effectiveTo", "effectiveToBasis", "repealedBy")
for s in statutes:  # keep the date fields together, after effectiveFromBasis
    out = {}
    for k, v in s.items():
        if k in DATE_FIELDS: continue
        out[k] = v
        if k == "effectiveFromBasis": out.update((f, s[f]) for f in DATE_FIELDS if s.get(f))
    s.clear(); s.update(out)
print("validity dates:", json.dumps(date_stats))

def is_local(s): return s["level"] == "地方性法规"
def statute_folder(s):
    second = s.get("branch") or s.get("issuer") or s.get("region")
    return "/".join(safe(x) for x in (s["level"], second) if x)
used = set()
for s in statutes:
    base = f"statutes/{statute_folder(s)}/{safe(s['title'])}（{s['publishedOn']}）"
    rel, n = base + ".json", 2
    while rel in used: rel = f"{base}-{n}.json"; n += 1
    used.add(rel); s["_file"] = rel
statutes.sort(key=lambda s: s["_file"])

def statute_meta(s):
    m = {k: v for k, v in s.items() if k not in ("articles", "paragraphs", "preamble", "appendix", "header", "schemaVersion") and not k.startswith("_") and v is not None}
    m["articleCount"] = len(s.get("articles", [])); m["file"] = s["_file"]
    return m

# ------------------------------------------------------------------ cases
cases = []
def related(strings):
    out = []
    for t in strings:
        law = re.search(r"《([^》]+)》", t)
        arts = re.findall(rf"第[{NUM}]+条(?:之[一二三四五六七八九十]+)?", t)
        if law and arts: out.append({"law": law.group(1), "articles": arts})
    return out
def paragraphs_of(sections):
    out, n = [], 0
    for heading, items in sections:
        items = [i.strip() for i in items if i and i.strip()]
        if not items: continue
        if heading: out.append({"kind": "h2", "number": None, "text": heading})
        for i in items: n += 1; out.append({"kind": "body", "number": n, "text": i})
    return out
def add_case(c, folder, name):
    c.setdefault("schemaVersion", 1)
    for k in ("refNo", "court", "caseNo", "cause", "region", "instance", "holding"): c.setdefault(k, "")
    for k in ("judgeDate", "entryDate"): c.setdefault(k, None)
    c.setdefault("keywords", []); c.setdefault("relatedStatutes", []); c.setdefault("isGuiding", False)
    c["charCount"] = sum(len(p["text"]) for p in c["paragraphs"])
    c["_file"] = f"cases/{folder}/{safe(name, 70)}.json"
    cases.append(c)

# 1) wesky820/rmfy-case-reader: the People's Court case library seed
raw_cases = os.path.join(DIST, "_raw_cases"); shutil.rmtree(raw_cases, ignore_errors=True); os.makedirs(raw_cases)
seed = os.path.join(DIST, "_seed.sqlite")
with gzip.open(os.path.join(SRC, "rmfy-case-reader", "Resources", "seed_cases.sqlite.gz")) as fi, open(seed, "wb") as fo: shutil.copyfileobj(fi, fo)
subprocess.run([sys.executable, os.path.join(REPO, "scripts", "export_cases.py"), seed, raw_cases, LOCK["rmfy-case-reader"]["commit"]], check=True, stdout=subprocess.DEVNULL)
guiding_numbers = set()
for meta in json.load(open(os.path.join(raw_cases, "index.json"), encoding="utf-8"))["cases"]:
    c = json.load(open(os.path.join(raw_cases, meta["file"]), encoding="utf-8"))
    c["sourceId"] = "rmfy-case-reader"
    g = re.match(r"指导性?案例(\d+)号", c["title"])
    if g: guiding_numbers.add(int(g.group(1)))
    add_case(c, f"{safe(c['category'])}/{safe(c['subCategory'] or '其他', 40)}", f"{c['refNo']} {c['title']}".strip())
shutil.rmtree(raw_cases); os.remove(seed)

# 2) lttxzmj/chinese-law-dataset: Supreme People's Court guiding cases and gazette cases
cl = os.path.join(SRC, "chinese-law-dataset")
gazette_titles = set()
for fn in sorted(os.listdir(os.path.join(cl, "guiding-cases"))):
    x = json.load(open(os.path.join(cl, "guiding-cases", fn), encoding="utf-8"))
    if not isinstance(x, dict) or "number" not in x or x["number"] in guiding_numbers: continue
    guiding_numbers.add(x.get("number"))
    kw = x.get("keywords") or []
    add_case({"id": hashlib.sha256(("cld/" + x["id"]).encode()).hexdigest()[:16], "title": f"指导性案例{x['number']}号：{x['title']}",
              "kind": "指导性案例", "isGuiding": True, "refNo": f"指导性案例{x['number']}号", "court": "最高人民法院", "entryDate": x.get("publishedAt"),
              "category": "指导性案例", "subCategory": kw[0] if kw else "其他", "keywords": kw, "holding": "\n".join(x.get("gist") or []),
              "relatedStatutes": related(x.get("relatedLaws") or []), "sourceId": "chinese-law-dataset", "officialUrl": x.get("sourceUrl"),
              "sourceUrl": blob_url("chinese-law-dataset", f"guiding-cases/{fn}"),
              "paragraphs": paragraphs_of([(x.get("issuedLine"), []), ("裁判要点", x.get("gist") or []), ("相关法条", x.get("relatedLaws") or []),
                                           ("基本案情", x.get("facts") or []), ("裁判结果", x.get("result") or []), ("裁判理由", x.get("reasoning") or [])])},
             f"指导性案例/{safe(kw[0] if kw else '其他', 40)}", f"指导性案例{x['number']}号 {x['title']}")
for fn in sorted(os.listdir(os.path.join(cl, "gazette-cases"))):
    x = json.load(open(os.path.join(cl, "gazette-cases", fn), encoding="utf-8"))
    if not isinstance(x, dict) or not x.get("issueYear"): continue
    gazette_titles.add(name_key(x["title"]))
    add_case({"id": hashlib.sha256(("cld/" + x["id"]).encode()).hexdigest()[:16], "title": x["title"], "kind": "公报案例",
              "refNo": f"《最高人民法院公报》{x['issueYear']}年第{x['issueNo']}期", "court": x.get("court") or "", "caseNo": x.get("caseNumber") or "",
              "category": "公报案例", "subCategory": str(x["issueYear"]), "holding": "\n".join(x.get("summary") or []),
              "sourceId": "chinese-law-dataset", "officialUrl": x.get("sourceUrl"), "sourceUrl": blob_url("chinese-law-dataset", f"gazette-cases/{fn}"),
              "paragraphs": paragraphs_of([("裁判摘要", x.get("summary") or []), ("正文", x.get("body") or [])])},
             f"公报案例/{x['issueYear']}", f"{x['issueYear']}年第{x['issueNo']}期 {x['title']}")

# 3) 13098806890/laws-data: cases printed in the Supreme People's Court Gazette that are still missing
for sub, kind in (("裁判文书", "公报案例"), ("指导案例", "公报案例")):
    d = os.path.join(ld, "最高人民法院公报", sub)
    for fn in sorted(os.listdir(d)):
        x = json.load(open(os.path.join(d, fn), encoding="utf-8"))
        title = x.get("title", "")
        g = re.match(r"指导性?案例(\d+)号", title)
        if not title or name_key(title) in gazette_titles or (g and int(g.group(1)) in guiding_numbers): continue
        gazette_titles.add(name_key(title))
        if g: guiding_numbers.add(int(g.group(1)))
        year = str(x.get("year") or "未注明")
        body = [l for l in (x.get("content") or "").split("\n") if l.strip()]
        if not body: continue
        add_case({"id": hashlib.sha256(("lawsdata/" + sub + "/" + fn).encode()).hexdigest()[:16], "title": title,
                  "kind": "指导性案例" if g else kind, "isGuiding": bool(g), "refNo": f"《最高人民法院公报》{x.get('issue') or ''}", "entryDate": x.get("pub_date") or None,
                  "category": "指导性案例" if g else "公报案例", "subCategory": year,
                  "keywords": [k for k in re.split(r"[、，,\s]+", x.get("keywords") or "") if k][:12], "holding": x.get("ruling_gist") or "",
                  "sourceId": "laws-data", "officialUrl": x.get("url"), "sourceUrl": blob_url("laws-data", f"最高人民法院公报/{sub}/{fn}"),
                  "paragraphs": paragraphs_of([(None, body)])},
                 f"{'指导性案例' if g else '公报案例'}/{year}", f"{x.get('issue') or ''} {title}".strip())

# 4) LawRefBook/Laws: typical cases grouped by topic
typical = os.path.join(laws_root, "案例")
for topic in sorted(os.listdir(typical)):
    if not os.path.isdir(os.path.join(typical, topic)): continue
    for fn in sorted(os.listdir(os.path.join(typical, topic))):
        if not fn.endswith(".md") or fn == "_index.md": continue
        text = open(os.path.join(typical, topic, fn), encoding="utf-8").read().replace("\r\n", "\n").replace("<!-- INFO END -->", "")
        title, sections, holding = fn[:-3], [(None, [])], []
        for line in (l.strip() for l in text.split("\n")):
            if not line: continue
            if line.startswith("# "): title = line[2:].strip()
            elif line.startswith("#"): sections.append((re.sub(r"^#+\s*", "", line), []))
            else:
                sections[-1][1].append(line)
                if sections[-1][0] in ("典型意义", "裁判要旨", "裁判要点"): holding.append(line)
        paras = paragraphs_of(sections)
        if not paras: continue
        add_case({"id": hashlib.sha256(f"案例/{topic}/{fn}".encode()).hexdigest()[:16], "title": title, "kind": "典型案例", "category": "典型案例",
                  "subCategory": topic, "keywords": [topic], "holding": "\n".join(holding), "sourceId": "lawrefbook",
                  "sourceUrl": blob_url("lawrefbook", f"案例/{topic}/{fn}"), "paragraphs": paras}, f"典型案例/{safe(topic, 40)}", title)
used = set()
for c in cases:
    if c["_file"] in used: c["_file"] = c["_file"][:-5] + "~" + c["id"][:6] + ".json"
    used.add(c["_file"])
cases.sort(key=lambda c: c["_file"])
def case_meta(c):
    m = {k: v for k, v in c.items() if k not in ("paragraphs", "schemaVersion", "_file", "relatedIndex")}
    m["paragraphCount"] = len(c["paragraphs"]); m["file"] = c["_file"]
    return m

# ------------------------------------------------------------------ reference tables
ref_dir = os.path.join(REPO, "reference")
def reference():
    hol = os.path.join(SRC, "holiday-cn")
    years = {}
    for fn in sorted(os.listdir(hol)):
        if re.match(r"\d{4}\.json$", fn):
            y = json.load(open(os.path.join(hol, fn), encoding="utf-8"))
            years[str(y["year"])] = {"papers": y.get("papers", []), "days": y.get("days", [])}
    write_json(os.path.join(ref_dir, "holidays.json"), {"schemaVersion": 1, "description": "国务院办公厅公布的法定节假日和调休安排。isOffDay=false 表示调休上班日。",
               "source": {"id": "holiday-cn", **{k: LOCK["holiday-cn"][k] for k in ("repository", "commit")}}, "years": years})
    write_json(os.path.join(ref_dir, "regions.json"), {"schemaVersion": 1, "description": "省、地、县三级行政区划代码。",
               "source": {"id": "cn-divisions", **{k: LOCK["cn-divisions"][k] for k in ("repository", "commit")}},
               "provinces": PROVINCES, "cities": CITIES, "areas": AREAS}, indent=None)
    crimes = []
    for line in open(os.path.join(SRC, "crime-kg", "data", "kg_crime.json"), encoding="utf-8"):
        if not line.strip(): continue
        x = json.loads(line)
        crimes.append({"category": x.get("crime_big"), "name": x.get("crime_small"), "concept": x.get("gainian"), "elements": x.get("tezheng"),
                       "determination": x.get("rending"), "punishment": x.get("chufa"), "statutes": x.get("fatiao"),
                       "interpretations": x.get("jieshi"), "defense": x.get("bianhu"), "originUrl": x.get("crime_link")})
    write_json(os.path.join(ref_dir, "crimes.json"), {"schemaVersion": 1, "status": "community",
               "description": "罪名知识（概念、构成特征、认定、处罚、法条、司法解释、辩护要点）。整理时间约为 2018 年，此后刑法修正案和司法解释的变化没有反映，使用前请核对现行规定。",
               "source": {"id": "crime-kg", **{k: LOCK["crime-kg"][k] for k in ("repository", "commit")}}, "crimes": crimes})
    refs = os.path.join(ld, "references")
    src = {"id": "laws-data", **{k: LOCK["laws-data"][k] for k in ("repository", "commit")}}
    write_json(os.path.join(ref_dir, "law-titles-en.json"), {"schemaVersion": 1, "description": "法律法规标题的英文译名（非官方译本）。", "source": src,
               "titles": json.load(open(os.path.join(refs, "law_title_en_map.json"), encoding="utf-8"))})
    write_json(os.path.join(ref_dir, "legal-terms-en.json"), {"schemaVersion": 1, "description": "常用法律术语中英对照（非官方）。", "source": src,
               "terms": json.load(open(os.path.join(refs, "legal_terms_glossary.json"), encoding="utf-8"))})
    out = []
    for r in json.load(open(os.path.join(refs, "article_references.json"), encoding="utf-8")):
        out.append({"law": r["from_law"], "article": r["from_article"], "refs": [{"law": t["to_law"], "article": t["to_article"], "type": t["type"]} for t in r["refs"]]})
    write_json(os.path.join(ref_dir, "article-references.json"), {"schemaVersion": 1, "description": "法条之间的引用关系（机器解析，本法自引和跨法引用）。", "source": src, "references": out}, indent=None)

# ------------------------------------------------------------------ readable tree
def toc(kind, metas, depth_of, title_of):
    groups = {}
    for r in metas: groups.setdefault(tuple(r["file"].split("/")[1:1 + depth_of(r)]), []).append(r)
    for g, items in groups.items():
        lines = [f"# {' / '.join(g)}", "", f"共 {len(items)} 个文件。", ""]
        lines += [f"- [{title_of(r)}]({urllib.parse.quote('/'.join(r['file'].split('/')[1 + len(g):]))})" for r in items]
        with open(os.path.join(REPO, kind, *g, "README.md"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(lines) + "\n")

national = [s for s in statutes if not is_local(s)]
local = [s for s in statutes if is_local(s)]
if not args.no_tree:
    for d in ("statutes", "cases"): shutil.rmtree(os.path.join(REPO, d), ignore_errors=True)
    for s in national: write_json(os.path.join(REPO, s["_file"]), {k: v for k, v in s.items() if not k.startswith("_")})
    metas = [statute_meta(s) for s in national]
    write_json(os.path.join(REPO, "statutes", "index.json"), {"schemaVersion": 2, "version": VERSION, "jurisdiction": "cn-mainland",
               "note": "只列全国性文件；地方性法规按省份打包发布，见 statutes/地方性法规/README.md 和 catalog.json。", "statutes": metas})
    toc("statutes", metas, lambda r: len(r["file"].split("/")) - 2, lambda r: f"{r['title']}（{r['publishedOn']} 公布" + (f"，{r['validity']}" if r.get("validity") else "") + "）")
    counts = {}
    for s in local: counts[s["region"]] = counts.get(s["region"], 0) + 1
    lines = ["# 地方性法规", "", f"共 {len(local)} 件，覆盖 {len(counts)} 个省级地区。体量较大，不逐个文件放进仓库，按省份打成数据包随版本发布，",
             "客户端按办案地区选装。数据同步自国家法律法规数据库（经 whthomas/china-laws）。", "", "| 地区 | 件数 | 数据包 |", "|---|---:|---|"]
    for region, n in sorted(counts.items(), key=lambda kv: REGION_CODES.get(kv[0], "99")):
        code = REGION_CODES.get(region, "00")
        lines.append(f"| {region} | {n} | [statutes-local-{code}.sqlite.gz](https://github.com/zaenzhang/lexorder-law-data/releases/latest/download/statutes-local-{code}.sqlite.gz) |")
    os.makedirs(os.path.join(REPO, "statutes", "地方性法规"), exist_ok=True)
    open(os.path.join(REPO, "statutes", "地方性法规", "README.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    for c in cases: write_json(os.path.join(REPO, c["_file"]), {k: v for k, v in c.items() if k != "_file"})
    cmetas = [case_meta(c) for c in cases]
    write_json(os.path.join(REPO, "cases", "index.json"), {"schemaVersion": 2, "version": VERSION, "jurisdiction": "cn-mainland", "cases": cmetas})
    toc("cases", cmetas, lambda r: 1, lambda r: "｜".join(x for x in (r["title"], r.get("caseNo") or r.get("refNo"), r.get("court")) if x))
    reference()

# ------------------------------------------------------------------ release packs
os.makedirs(DIST, exist_ok=True)
packs = []
def finish_pack(pid, kind, title, raw_path, counts, extra=None, content=None):
    """content: the pack's contentSha256 (computed here for SQLite packs)."""
    if content is None: content = packinfo.sqlite_sha256(raw_path)
    raw = open(raw_path, "rb").read()
    name = os.path.basename(raw_path) + ".gz"
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=9, mtime=0) as g: g.write(raw)
    data = buf.getvalue()
    open(os.path.join(DIST, name), "wb").write(data); os.remove(raw_path)
    packs.append({"id": pid, "kind": kind, "title": title, "version": VERSION, "schemaVersion": 1, "file": name, "url": RELEASE_URL + name,
                  "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "rawSize": len(raw), "rawSha256": hashlib.sha256(raw).hexdigest(),
                  "contentSha256": content, "counts": counts, "jurisdiction": "cn-mainland", **(extra or {})})

STATUTE_SCHEMA = """
pragma journal_mode=off; pragma synchronous=off;
create table meta(key text primary key, value text not null);
create table statutes(
  id text primary key, title text not null, short_name text, name_key text not null, level text not null, branch text, issuer text,
  region text, region_code text, office text, doc_type text, doc_number text, published_on text not null, effective_from text,
  effective_from_basis text, effective_to text, validity text, structure text not null, official_url text, source_id text not null,
  source_url text, status text, article_count integer not null, extra text, effective_to_basis text, repealed_by text);
create index statutes_name on statutes(name_key, published_on);
create table articles(
  statute_id text not null, seq integer not null, number integer, sub_number integer not null default 0, label text, chapter text,
  text text not null, primary key(statute_id, seq)) without rowid;
create index articles_number on articles(statute_id, number, sub_number);
"""
def statute_pack(pid, title, docs, extra=None):
    path = os.path.join(DIST, pid + ".sqlite")
    if os.path.exists(path): os.remove(path)
    db = sqlite3.connect(path); db.executescript(STATUTE_SCHEMA)
    rows = 0
    for s in docs:
        more = {k: s[k] for k in ("preamble", "appendix", "header", "gazetteIssue", "sourcePath", "originalEffectiveFrom", "headingsSource") if s.get(k)}
        db.execute("insert into statutes values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            s["id"], s["title"], s.get("shortName"), name_key(s["title"]), s["level"], s.get("branch"), s.get("issuer"), s.get("region"),
            s.get("regionCode"), s.get("office"), s.get("docType"), s.get("docNumber"), s["publishedOn"], s.get("effectiveFrom"),
            s.get("effectiveFromBasis"), s.get("effectiveTo"), s.get("validity"), s["structure"], s.get("officialUrl"), s["sourceId"],
            s.get("sourceUrl"), s.get("status"), len(s.get("articles", [])), json.dumps(more, ensure_ascii=False) if more else None,
            s.get("effectiveToBasis"), s.get("repealedBy")))
        if s["structure"] == "articles":
            body = [(s["id"], i, a["number"], a.get("subNumber", 0), a["label"], a.get("chapter"), a["text"]) for i, a in enumerate(s["articles"])]
        else:
            body = [(s["id"], i, None, 0, None, None, p) for i, p in enumerate(s["paragraphs"])]
        db.executemany("insert into articles values(?,?,?,?,?,?,?)", body); rows += len(body)
    for k, v in (("kind", "statutes"), ("pack", pid), ("version", VERSION), ("schemaVersion", "1"), ("jurisdiction", "cn-mainland")):
        db.execute("insert into meta values(?,?)", (k, v))
    db.commit(); db.execute("vacuum"); db.close()
    finish_pack(pid, "statutes", title, path, {"statutes": len(docs), "articles": sum(len(s.get("articles", [])) for s in docs), "rows": rows}, extra)

statute_pack("statutes-national", "全国性法律法规（法律、法律解释、行政法规、监察法规、司法解释、司法文件、部门规章）", national)
by_region = {}
for s in local: by_region.setdefault(s["region"], []).append(s)
for region, docs in sorted(by_region.items(), key=lambda kv: REGION_CODES.get(kv[0], "99")):
    code = REGION_CODES.get(region, "00")
    statute_pack(f"statutes-local-{code}", f"地方性法规：{region}", docs, {"region": region, "regionCode": code})

path = os.path.join(DIST, "cases.sqlite")
if os.path.exists(path): os.remove(path)
db = sqlite3.connect(path)
db.executescript("""
pragma journal_mode=off; pragma synchronous=off;
create table meta(key text primary key, value text not null);
create table cases(
  id text primary key, title text not null, kind text, is_guiding integer not null default 0, ref_no text, court text, case_no text,
  cause text, judge_date text, entry_date text, category text, sub_category text, region text, instance text, keywords text,
  holding text, char_count integer, source_id text not null, source_url text, official_url text);
create index cases_category on cases(category, sub_category, judge_date);
create table case_paragraphs(case_id text not null, seq integer not null, kind text not null, number integer, text text not null,
  primary key(case_id, seq)) without rowid;
create table case_statutes(case_id text not null, law text not null, law_key text not null, article text not null, article_number integer);
create index case_statutes_law on case_statutes(law_key, article_number);
create index case_statutes_case on case_statutes(case_id);
""")
seen, kinds = set(), {}
for c in cases:
    if c["id"] in seen: c["id"] = hashlib.sha256(c["_file"].encode()).hexdigest()[:16]
    seen.add(c["id"]); kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    db.execute("insert into cases values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
        c["id"], c["title"], c["kind"], int(bool(c["isGuiding"])), c["refNo"], c["court"], c["caseNo"], c["cause"], c["judgeDate"], c["entryDate"],
        c["category"], c["subCategory"], c["region"], c["instance"], "、".join(c["keywords"]), c["holding"], c["charCount"], c["sourceId"],
        c.get("sourceUrl"), c.get("officialUrl")))
    db.executemany("insert into case_paragraphs values(?,?,?,?,?)", [(c["id"], i, p["kind"], p["number"], p["text"]) for i, p in enumerate(c["paragraphs"])])
    for ref in c["relatedStatutes"]:
        for art in ref["articles"]:
            m = re.match(rf"第([{NUM}]+)条", art)
            db.execute("insert into case_statutes values(?,?,?,?,?)", (c["id"], ref["law"], name_key(ref["law"]), art, cn2int(m.group(1)) if m else None))
for k, v in (("kind", "cases"), ("pack", "cases"), ("version", VERSION), ("schemaVersion", "1"), ("jurisdiction", "cn-mainland")):
    db.execute("insert into meta values(?,?)", (k, v))
db.commit(); db.execute("vacuum"); db.close()
finish_pack("cases", "cases", "案例（人民法院案例库、指导性案例、公报案例、典型案例）", path, {"cases": len(cases), "byKind": kinds})

tar_path = os.path.join(DIST, "reference.tar")
ref_files = []
with tarfile.open(tar_path, "w") as tar:
    for fn in sorted(os.listdir(ref_dir)):
        if not fn.endswith(".json"): continue
        info = tarfile.TarInfo("reference/" + fn); data = open(os.path.join(ref_dir, fn), "rb").read()
        info.size, info.mtime, info.mode = len(data), 0, 0o644
        tar.addfile(info, io.BytesIO(data))
        ref_files.append((info.name, packinfo.json_without(data, ("source", "commit"))))
finish_pack("reference", "reference", "参考表（节假日、行政区划、罪名、译名、法条引用）", tar_path,
            {"files": sorted(f for f in os.listdir(ref_dir) if f.endswith(".json"))}, content=packinfo.files_sha256(ref_files))

levels, validity = {}, {}
for s in statutes:
    levels[s["level"]] = levels.get(s["level"], 0) + 1
    validity[s.get("validity") or "未标注"] = validity.get(s.get("validity") or "未标注", 0) + 1
practice_packs = practice.build_packs(REPO, DIST, VERSION, RELEASE_URL)
if COMMITTED: packinfo.take_committed(packs + practice_packs, COMMITTED)
else: packinfo.set_updated_in(packs + practice_packs, PREVIOUS, VERSION)
catalog = {
    "schemaVersion": 1, "version": VERSION, "jurisdiction": "cn-mainland",
    "notesUrl": packinfo.NOTES_URL.format(version=VERSION),
    "summary": {"statutes": len(statutes), "national": len(national), "local": len(local),
                "articles": sum(len(s.get("articles", [])) for s in statutes), "unnumbered": stats["unnumbered"],
                "effectiveDateFromPublication": sum(1 for s in statutes if s["effectiveFromBasis"] == "publication" and not s.get("originalEffectiveFrom")),
                "byLevel": levels, "byValidity": validity, "bySource": stats["sources"], "cases": len(cases), "casesByKind": kinds},
    "sources": list(LOCK.values()), "packs": [packinfo.order_entry(p) for p in packs],
    # Listed apart from packs: clients released before practice packs existed reject a pack kind they do not know.
    "practice": [packinfo.order_entry(p) for p in practice_packs],
}
write_json(os.path.join(DIST, "catalog.json"), catalog)
if not args.no_tree: write_json(os.path.join(REPO, "catalog.json"), catalog)

# Quality report: attached to the release, not part of catalog.json.
national_chains = {k: m for k, m in chains.items() if not k[0]}
local_chains = {k: m for k, m in chains.items() if k[0]}
write_json(os.path.join(DIST, "quality.json"), {
    "schemaVersion": 1, "version": VERSION, "description": quality.DESCRIPTION,
    "jurisdictions": {"cn-mainland": {"statutes": {
        "national": quality.statute_report(national, national_chains, leaked_headings),
        "local": quality.statute_report(local, local_chains, leaked_headings)}}}})
with open(os.path.join(DIST, "SHA256SUMS"), "w", newline="\n") as f:
    for p in packs + catalog["practice"]: f.write(f"{p['sha256']}  {p['file']}\n")
print(json.dumps(catalog["summary"], ensure_ascii=False, indent=1))
print("packs:", len(packs) + len(catalog["practice"]), "total", sum(p["size"] for p in packs + catalog["practice"]) // 1048576, "MB")
