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
            for m in found:
                rest = PAREN.sub("", part[m.end():])
                if MENTIONED.match(rest) and m is not found[-1]: continue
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


def find(rows, name_key):
    """[{region, _name, effectiveTo, repealedBy, publishedOn}] from the clauses in rows. Of several versions of
    the repealing document that repeat the clause, the first one counts."""
    best = {}
    for row in rows:
        if row.get("docType") == "修改、废止的决定":
            clauses = [("", decided_titles(row["title"], row.get("paragraphs", ())))]
        else:
            clauses = [(a["label"], repealed_titles(a["text"])) for a in row.get("articles", ()) if "废止" in a["text"]]
        for label, titles in clauses:
            for title in titles:
                key = (row.get("region") or "", name_key(title))
                if key[1] == name_key(row["title"]): continue  # its own earlier version: the version chain covers it
                item = {"title": title, "_name": key[1], "region": row.get("region"), "publishedOn": row["publishedOn"],
                        "effectiveTo": max(row["effectiveFrom"], row["publishedOn"]) if row["effectiveFromBasis"] == "publication" else row["effectiveFrom"],
                        "repealedBy": f"《{quoted(row['title'])}》{label}", "by": row["id"]}
                old = best.get((key, name_key(row["title"])))
                if not old or (item["publishedOn"], item["by"]) < (old["publishedOn"], old["by"]): best[key, name_key(row["title"])] = item
    return sorted(best.values(), key=lambda r: (r["region"] or "", r["_name"], r["publishedOn"], r["by"]))
