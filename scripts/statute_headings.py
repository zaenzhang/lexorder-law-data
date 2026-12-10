#!/usr/bin/env python3
"""Copy chapter headings from the statutes/ tree into the curated statutes of the practice pack.

  python3 scripts/statute_headings.py --repo . [--check]

The curated statutes (jurisdictions/<code>/statutes/*.json) are maintained by hand and carry no chapter
headings of their own. For each of them this script looks in statutes/ for the same document: same name,
same publication date and exactly the same sequence of article labels. When several tree files share the
name and date, the one with the same labels is used; if that is still more than one, the script fails.
It then copies each article's "chapter" and the document's "headingsSource" (where headings of an old
text were taken from, see extra/statutes/). Article text and versionId are never touched.

With --check nothing is written; the script fails when a curated statute's headings differ from the tree
(the tree has headings and the curated file has none, or they disagree). The release workflow runs it.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cn_text import name_key  # the tree is mainland China's national statutes


def load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)


def dump(path, value):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2); f.write("\n")


def with_key(d, key, value, before):
    """d with key set to value (or removed when value is None), placed right before the key `before`."""
    out = {}
    for k, v in d.items():
        if k == key: continue
        if k == before and value is not None: out[key] = value
        out[k] = v
    if value is not None and key not in out: out[key] = value
    return out


def article_with_chapter(a, chapter):
    out = {}
    for k, v in a.items():
        if k == "chapter": continue
        out[k] = v
        if k == "label" and chapter: out["chapter"] = chapter
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--check", action="store_true", help="only check, write nothing")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    tree = load(os.path.join(repo, "statutes", "index.json"))
    folder = os.path.join(repo, "jurisdictions", tree["jurisdiction"], "statutes")
    by_key = {}
    for meta in tree["statutes"]:
        if meta.get("structure") == "articles": by_key.setdefault((name_key(meta["title"]), meta["publishedOn"]), []).append(meta)
    index_path = os.path.join(folder, "index.json")
    index = load(index_path)
    differ, unmatched, written, errors = [], [], 0, []
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".json") or fn == "index.json": continue
        path = os.path.join(folder, fn)
        doc = load(path)
        labels = [a["label"] for a in doc["articles"]]
        found = [load(os.path.join(repo, m["file"])) for m in by_key.get((name_key(doc["title"]), doc["publishedOn"]), [])]
        same = [t for t in found if [a["label"] for a in t["articles"]] == labels]
        if len(same) > 1:
            errors.append(f"{fn}: {len(same)} tree files have the same name, date and article labels"); continue
        if not same:
            unmatched.append(f"{fn}: " + ("no tree file with the same name and date" if not found else "article labels differ from the tree")); continue
        src = same[0]
        want = [a.get("chapter") for a in src["articles"]]
        have = [a.get("chapter") for a in doc["articles"]]
        source = src.get("headingsSource")
        if want == have and source == doc.get("headingsSource"): continue
        differ.append(f"{fn}: {sum(1 for x, y in zip(want, have) if x != y)} article headings differ from {src['id']}"
                      + ("" if source == doc.get("headingsSource") else ", headingsSource differs"))
        if args.check: continue
        doc["articles"] = [article_with_chapter(a, c) for a, c in zip(doc["articles"], want)]
        doc = with_key(doc, "headingsSource", source, "articles")
        dump(path, doc)
        index["statutes"] = [with_key(e, "headingsSource", source, "file") if e["file"] == fn else e for e in index["statutes"]]
        written += 1
    if written: dump(index_path, index)
    for line in unmatched: print("not in the tree:", line)
    for line in errors: print("error:", line, file=sys.stderr)
    if args.check:
        for line in differ: print("differs:", line, file=sys.stderr)
        if differ or errors: sys.exit(1)
        print(f"ok: headings of {len(os.listdir(folder)) - 1 - len(unmatched)} curated statutes match the tree")
    else:
        for line in differ: print("updated:", line)
        if errors: sys.exit(1)


if __name__ == "__main__":
    main()
