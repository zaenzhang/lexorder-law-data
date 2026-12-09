"""Export the case seed database into JSON files. Usage: export_cases.py <seed.sqlite> <out_dir> <source_commit>"""
import hashlib, json, os, re, sqlite3, sys

src, out, commit = sys.argv[1], sys.argv[2], sys.argv[3]
db = sqlite3.connect(src)
db.row_factory = sqlite3.Row

def statutes(text):
    """Pull 《法规》第N条、第M条 references out of the related-index field."""
    found = []
    for line in text.splitlines():
        for m in re.finditer(r"《([^》]+)》((?:[^《\n]*?第[0-9〇零一二三四五六七八九十百千]+条(?:之[一二三四五六七八九十]+)?(?:第[0-9一二三四五六七八九十]+[款项])*[、，,]?)*)", line):
            arts = re.findall(r"第([0-9〇零一二三四五六七八九十百千]+)条(之[一二三四五六七八九十]+)?", m.group(2))
            if not arts: continue
            found.append({"law": m.group(1), "articles": ["第" + a + "条" + b for a, b in arts]})
    return found

index = []
for doc in db.execute("select * from docs order by category, sub_category, judge_date, id"):
    paras = [{"kind": p["kind"], "number": p["number"] or None, "text": p["text"]}
             for p in db.execute("select kind, number, text from paras where doc_id=? order by idx", (doc["id"],))]
    related = doc["related_index"] or ""
    meta = {
        "id": doc["id"], "title": doc["title"], "kind": doc["kind"], "isGuiding": bool(doc["is_guiding"]),
        "refNo": doc["ref_no"], "court": doc["court"], "caseNo": doc["case_no"], "cause": doc["cause"],
        "judgeDate": doc["judge_date"] or None, "entryDate": doc["entry_date"] or None,
        "category": doc["category"], "subCategory": doc["sub_category"], "region": doc["region"], "instance": doc["instance"],
        "keywords": [k for k in re.split(r"[,，、\s]+", doc["keywords"] or "") if k],
        "holding": doc["holding"] or "", "relatedIndex": related, "relatedStatutes": statutes(related),
        "charCount": doc["char_count"],
    }
    body = json.dumps({"schemaVersion": 1, **meta, "paragraphs": paras}, ensure_ascii=False, indent=1)
    file = f"{doc['category']}/{doc['id']}.json"
    os.makedirs(os.path.join(out, doc["category"]), exist_ok=True)
    with open(os.path.join(out, file), "w", encoding="utf-8") as f: f.write(body + "\n")
    del meta["relatedIndex"]
    index.append({**meta, "file": file, "sha256": hashlib.sha256(body.encode()).hexdigest(), "paragraphCount": len(paras)})

with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
    json.dump({"schemaVersion": 1, "jurisdiction": "cn-mainland",
               "source": {"id": "rmfy-case-reader", "repository": "https://github.com/wesky820/rmfy-case-reader",
                          "file": "Resources/seed_cases.sqlite.gz", "commit": commit},
               "cases": index}, f, ensure_ascii=False, indent=1)
print(len(index), "cases", sum(1 for c in index if c["relatedStatutes"]), "with parsed statutes")
