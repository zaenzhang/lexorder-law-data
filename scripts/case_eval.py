#!/usr/bin/env python3
"""Generate the similar-case search evaluation set from a built cases pack.

  python3 scripts/case_eval.py --pack dist/cases.sqlite.gz --catalog catalog.json --repo . \
      --out eval/case-search/cn-mainland.json

A smoke test, not a quality bar (that needs queries written and judged by lawyers):
  * Terms: every case keyword, minus category words, causes of action (and crime names), place names,
    court levels, outcomes and a few common words; kept when 3 to 200 cases contain it in their body text.
  * Queries: for a sample of cases (fixed seed, a quota per kind of case), 2 or 3 terms found in the case's
    body text that are neither its own keywords nor its cause, joined by spaces as a user would type them.
  * Judgments: the case itself 2; other cases with the same cause that cite one of the same articles
    (same statute name key and the same article label, 之一 included) 1.
The output records the pack's version and contentSha256 so a runner can tell which data it was made from.
Only the Python standard library is used; the same pack always gives the same file.
"""
import argparse, gzip, json, os, random, re, shutil, sqlite3, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packinfo  # noqa: E402
from cn_text import NUM, cn2int  # noqa: E402

SEED = 20261210
QUERIES = 300
MIN_PER_KIND = 25
KINDS = ("指导性案例", "参考案例", "公报案例", "典型案例")
DF_RANGE = (3, 200)
TERM_LENGTH = (2, 12)
TERMS_PER_QUERY = (2, 3)
CATEGORY_WORDS = ["刑事", "民事", "行政", "执行", "国家赔偿", "刑事诉讼", "民事诉讼", "行政诉讼", "商事", "知识产权", "海事", "环境资源",
                  "执行监督", "执行复议", "执行异议", "刑事附带民事诉讼", "行政赔偿", "司法赔偿", "公益诉讼"]
STOPWORDS = ["认定", "法律", "当事人", "最高人民法院", "人民法院", "法院", "案件", "判决", "裁定", "审理", "适用", "原告", "被告",
             "上诉人", "被上诉人", "申请人", "被申请人", "第三人", "一审", "二审", "再审", "终审", "重审", "基层人民法院",
             "中级人民法院", "高级人民法院", "专门人民法院", "自然人", "法人", "国家机关", "其他组织", "非法人组织", "支持原告",
             "部分支持", "驳回诉请", "驳回起诉", "维持原判", "改判", "发回重审", "撤销原判", "调解", "和解", "其他"]
ARTICLE = re.compile(rf"第([{NUM}]+)条(?:之([一二三四五六七八九十]+))?")


def load(pack):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "cases.sqlite")
        with gzip.open(pack) as fi, open(path, "wb") as fo: shutil.copyfileobj(fi, fo)
        digest = packinfo.sqlite_sha256(path)
        db = sqlite3.connect(path)
        cases = {}
        for cid, kind, cause, keywords in db.execute("select id, kind, cause, keywords from cases order by id"):
            cases[cid] = {"id": cid, "kind": kind, "cause": cause or "", "keywords": [k for k in (keywords or "").split("、") if k],
                          "body": [], "articles": set()}
        for cid, text in db.execute("select case_id, text from case_paragraphs where kind = 'body' order by case_id, seq"):
            cases[cid]["body"].append(text)
        for cid, law_key, article in db.execute("select case_id, law_key, article from case_statutes order by rowid"):
            m = ARTICLE.match(article)
            if m: cases[cid]["articles"].add((law_key, cn2int(m.group(1)), cn2int(m.group(2)) if m.group(2) else 0))
        db.close()
    for c in cases.values(): c["body"] = "\n".join(c["body"])
    return cases, digest


def cause_names(repo):
    """Names of causes of action and crimes from the practice data (jurisdictions/cn-mainland/causes.json)."""
    out = set()
    path = os.path.join(repo, "jurisdictions", "cn-mainland", "causes.json")
    if not os.path.exists(path): return out
    def walk(nodes):
        for n in nodes:
            out.add(n["name"]); walk(n.get("children", []))
    with open(path, encoding="utf-8") as f: walk(json.load(f)["causes"])
    return out


def place_names(repo):
    out = set()
    path = os.path.join(repo, "jurisdictions", "cn-mainland", "regions.json")
    if not os.path.exists(path): return out
    def walk(value):
        if isinstance(value, dict):
            if isinstance(value.get("name"), str): out.add(value["name"])
            for v in value.values(): walk(v)
        elif isinstance(value, list):
            for v in value: walk(v)
    with open(path, encoding="utf-8") as f: walk(json.load(f))
    return out


def vocabulary(cases, causes, places):
    stop = set(CATEGORY_WORDS) | set(STOPWORDS) | places | {p[:-1] for p in places if p.endswith(("省", "市"))}
    case_causes = {c["cause"] for c in cases.values() if c["cause"]} | causes
    terms = set()
    for c in cases.values():
        for k in c["keywords"]:
            k = k.strip()
            if not (TERM_LENGTH[0] <= len(k) <= TERM_LENGTH[1]) or k in stop or k in case_causes: continue
            if k.endswith(("罪", "纠纷")) or k + "纠纷" in case_causes or k + "罪" in case_causes: continue
            if re.search(r"[\s\d０-９A-Za-z\"“”'‘’《》（）()]", k): continue
            terms.add(k)
    return sorted(terms)


def document_frequency(cases, terms):
    """{term: sorted case ids whose body contains it}, for terms in the DF band. A bigram index narrows the
    candidates; each is then checked with a plain substring test."""
    ids = sorted(cases)
    bodies = [cases[i]["body"] for i in ids]
    postings = {}
    for n, body in enumerate(bodies):
        for bg in {body[i:i + 2] for i in range(len(body) - 1)}: postings.setdefault(bg, []).append(n)
    postings = {k: set(v) for k, v in postings.items()}
    out = {}
    for t in terms:
        grams = sorted((postings.get(t[i:i + 2], set()) for i in range(len(t) - 1)), key=len)
        if not grams or not grams[0]: continue
        cand = set(grams[0])
        for g in grams[1:]: cand &= g
        if len(cand) < DF_RANGE[0]: continue
        hits = [n for n in sorted(cand) if t in bodies[n]]
        if DF_RANGE[0] <= len(hits) <= DF_RANGE[1]: out[t] = [ids[n] for n in hits]
    return out


def own_term(term, words):
    """True when the term is one of the case's own labels (keyword or cause), or part of one."""
    return any(term == w or term in w or (len(w) >= 3 and w in term) for w in words if w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True, help="cases.sqlite.gz from a build")
    ap.add_argument("--catalog", required=True, help="catalog.json of the same build")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with open(args.catalog, encoding="utf-8") as f: catalog = json.load(f)
    entry = next(p for p in catalog["packs"] if p["id"] == "cases")
    cases, digest = load(args.pack)
    if digest != entry["contentSha256"]:
        raise SystemExit(f"{args.pack} is not the cases pack of {args.catalog} (contentSha256 {digest} != {entry['contentSha256']})")
    terms = document_frequency(cases, vocabulary(cases, cause_names(args.repo), place_names(args.repo)))
    found = {}
    for t, hits in terms.items():
        for cid in hits: found.setdefault(cid, []).append(t)
    eligible = {}
    for cid, ts in found.items():
        c = cases[cid]
        mine = c["keywords"] + [c["cause"]]
        ok = sorted(t for t in ts if not own_term(t, mine))
        if len(ok) >= TERMS_PER_QUERY[0]: eligible[cid] = ok
    by_kind = {k: sorted(cid for cid in eligible if cases[cid]["kind"] == k) for k in KINDS}
    total = sum(len(v) for v in by_kind.values())
    quota = {k: min(len(v), max(MIN_PER_KIND, QUERIES * len(v) // total)) for k, v in by_kind.items()}
    largest = max(by_kind, key=lambda k: len(by_kind[k]))
    quota[largest] = min(len(by_kind[largest]), quota[largest] + QUERIES - sum(quota.values()))

    rng = random.Random(SEED)
    by_cause_article = {}
    for c in cases.values():
        if c["cause"]:
            for a in c["articles"]: by_cause_article.setdefault((c["cause"], a), set()).add(c["id"])
    queries = []
    for kind in KINDS:
        for cid in rng.sample(by_kind[kind], quota[kind]):
            pool = list(eligible[cid])
            rng.shuffle(pool)
            want = rng.choice(TERMS_PER_QUERY)
            chosen = []
            for t in pool:
                if all(t not in u and u not in t for u in chosen): chosen.append(t)
                if len(chosen) == want: break
            c = cases[cid]
            related = set()
            for a in c["articles"]: related |= by_cause_article.get((c["cause"], a), set())
            judgments = {cid: 2, **{r: 1 for r in sorted(related) if r != cid}}
            queries.append({"id": f"q{len(queries) + 1:04d}", "q": " ".join(chosen), "seedCase": cid, "caseKind": kind, "judgments": judgments})

    counts = {k: sum(1 for q in queries if q["caseKind"] == k) for k in KINDS}
    with_related = sum(1 for q in queries if len(q["judgments"]) > 1)
    notes = ("冒烟测试用的类案检索评估集，由 scripts/case_eval.py 从案例包自动生成，不代表律师判断。查询词取自案例正文里出现、"
             "但不是该案例自身关键词或案由的法律术语（术语表来自全体案例关键词，去掉类别词、案由和罪名、地名、法院层级、裁判结果和常用词，"
             f"只留正文文档频次 {DF_RANGE[0]}–{DF_RANGE[1]} 的词），每条 {TERMS_PER_QUERY[0]}–{TERMS_PER_QUERY[1]} 个词，用空格分隔。"
             "相关度：该案例本身 2；案由相同且引用了同一法条（同一法规、同一条文标签，含“之一”）的其他案例 1。"
             "各类案例的查询数：" + "，".join(f"{k} {n}" for k, n in counts.items()) + f"；有 1 级相关案例的查询 {with_related} 条。"
             "律师撰写和判断的评估集下一期提供，格式相同，status 为 judged。")
    out = {
        "schemaVersion": 1, "jurisdiction": catalog["jurisdiction"], "status": "generated", "notes": notes,
        "generator": {"script": "scripts/case_eval.py", "seed": SEED, "params": {
            "queries": QUERIES, "minPerKind": MIN_PER_KIND, "kinds": list(KINDS), "termsPerQuery": list(TERMS_PER_QUERY),
            "documentFrequency": list(DF_RANGE), "termLength": list(TERM_LENGTH), "termSource": "case_paragraphs kind=body",
            "categoryWords": CATEGORY_WORDS, "stopwords": STOPWORDS,
            "excluded": "causes of action and crime names (cases.cause, causes.json, terms ending in 罪 or 纠纷), place names (regions.json)",
            "relevance": {"2": "the seed case", "1": "same cause and cites the same article (law_key + article label, 之一 included)"}}},
        "data": {"pack": "cases", "version": catalog["version"], "contentSha256": entry["contentSha256"]},
        "queries": queries,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1); f.write("\n")
    print(f"{len(queries)} queries from {len(eligible)} eligible cases, {len(terms)} terms;", json.dumps(counts, ensure_ascii=False),
          f"with related cases: {with_related}")


if __name__ == "__main__":
    main()
