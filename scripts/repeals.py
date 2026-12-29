"""Repeal clauses in mainland China texts: "……的《甲办法》同时废止" ends the 甲办法 when the document that says
so takes effect. Only clauses that repeal whole documents named in 《》 count; a clause about some provisions of
a document, or about provisions that conflict with the new text, is ignored.
"""
import re

TITLE = re.compile(r"《((?:[^《》]|《[^《》]*》)+)》")
PAREN = re.compile(r"（[^（）]*）|\([^()]*\)|〔[^〕]*〕")
CLAUSE = re.compile(r"(?:同时|即行|相应)(?:予以)?废止")
# All that may stand between the last title and 废止; anything else (第三条, 中有关收费的规定) means a part of it.
WHOLE = re.compile(r"[，,\s]*(?:自本[^，《]{1,8}之日起)?[，,\s]*")
CONFLICT = re.compile(r"不一致|抵触|不符|不相符|相冲突")
# A title that is only mentioned: "根据《关于修改…的决定》修正的《甲》", "《乙》施行之日起"
MENTIONED = re.compile(r"\s*(?:的?(?:修正|修改|修订|批准|规定|决定|施行|实施|生效|公布|发布|第[^，、]{1,12}[条款项])|第|中|的?有关|的?部分)")

# What follows a title that is one of several: the next one. Not "鼓励类和《乙》" (a part) or "予以公布，自…起施行，《乙》" (the new text).
NEXT = re.compile(r"\s*(?:[、，,；:：《]|和|及|以及|与|或|并|(?:[^《，、]{0,12}第?\s*\d+\s*号）?[、，,]))")
STARTS = re.compile(r"起(?:正式)?(?:施行|实施|执行|生效|试行)(?!的)")  # "2003年6月16日起施行的《乙》" describes the next one


def quoted(title):
    return title.replace("《", "〈").replace("》", "〉")


def repealed_titles(text):
    """Names of the documents that a provision repeals as a whole, in order."""
    out = []
    for sentence in re.split(r"[。；;\n]", text):
        end = 0
        for clause in CLAUSE.finditer(sentence):
            part, end = sentence[end:clause.start()], clause.end()
            if CONFLICT.search(part): continue
            found = list(TITLE.finditer(part))
            if not found: continue
            tail = PAREN.sub("", part[found[-1].end():])
            if not WHOLE.fullmatch(tail): continue
            for m, following in zip(found, found[1:] + [None]):
                if following:
                    rest = PAREN.sub("", part[m.end():])
                    if MENTIONED.match(rest) or not NEXT.match(rest) or STARTS.search(part[m.end():following.start()]): continue
                title = re.sub(r"\s", "", m.group(1))
                if title not in out: out.append(title)
    return out


LISTED = re.compile(r"废止(?:(?:下列|以下)[^：《]{0,20}：)?\s*(《(?:[^《》]|《[^《》]*》)+》(?:(?:（[^（）]*）|\([^()]*\))?(?:、|和|及|以及|，)*《(?:[^《》]|《[^《》]*》)+》)*)(?!\s*(?:第|中|的?有关|的?部分))")


def decided_titles(title, paragraphs):
    """Names of the documents that a decision (docType 修改、废止的决定) repeals: "关于废止《甲》的决定" and
    paragraphs that say "废止《甲》、《乙》"."""
    out = []
    for text in [title] + list(paragraphs):
        text = re.sub(r"\s", "", text)
        for m in LISTED.finditer(text):
            for t in TITLE.finditer(m.group(1)):
                if t.group(1) not in out: out.append(t.group(1))
    return out


DATED = re.compile(r"自\s*(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日\s*起(?:正式)?(?:施行|实施|执行|生效|试行)")
AMENDED = re.compile(r"修正|修订|修改")  # in the enactment history above the text: "（2003年…通过　根据…修正）"


def repealed_on(row, texts, i):
    """Day the clause in texts[i] took effect, None when it cannot be told. An amended edition repeats the first
    edition's clause, so the date in the text counts, not the edition's own; without one, only a first edition's does."""
    for text in (texts[i], "\n".join(texts)):
        found = DATED.findall(text)
        if found: return "%04d-%02d-%02d" % tuple(int(x) for x in found[-1])
    history = list(row.get("header") or ()) + [p for p in row.get("preamble") or () if p.lstrip().startswith(("（", "("))]
    if row.get("_amended") or row["effectiveFromBasis"] == "inherited" or any(map(AMENDED.search, history)): return None
    return max(row["effectiveFrom"], row["publishedOn"])


def find(rows, name_key):
    """[{region, _name, effectiveTo, repealedBy, publishedOn}] from the clauses in rows. Of several versions of
    the repealing document that repeat the clause, the first one with a date counts."""
    best = {}
    for row in rows:
        if row.get("docType") == "修改、废止的决定":
            on = max(row["effectiveFrom"], row["publishedOn"]) if row["effectiveFromBasis"] == "publication" else row["effectiveFrom"]
            clauses = [("", decided_titles(row["title"], row.get("paragraphs", ())), on)]
        else:
            parts = [(a["label"], a["text"]) for a in row.get("articles", ())] or [("", p) for p in row.get("paragraphs", ())]
            texts = [text for _, text in parts]
            clauses = [(label, repealed_titles(text), repealed_on(row, texts, i)) for i, (label, text) in enumerate(parts) if "废止" in text]
        for label, titles, on in clauses:
            if not on: continue
            for title in titles:
                key = (row.get("region") or "", name_key(title))
                same = key[1] == name_key(row["title"])  # its own earlier edition
                item = {"title": title, "_name": key[1], "region": row.get("region"), "publishedOn": row["publishedOn"],
                        "effectiveTo": on,
                        "repealedBy": f"《{quoted(row['title'])}》{label}", "by": row["id"], "same": same}
                by = row["id"] if same else name_key(row["title"])
                old = best.get((key, by))
                if not old or (item["publishedOn"], item["by"]) < (old["publishedOn"], old["by"]): best[key, by] = item
    return sorted(best.values(), key=lambda r: (r["region"] or "", r["_name"], r["publishedOn"], r["by"]))
