#!/usr/bin/env python3
"""Build one practice pack per folder in jurisdictions/.

A practice pack is what the app needs to work in a jurisdiction besides the large libraries: the
jurisdiction profile, deadline rules, holiday calendars, document templates and styles, review
libraries, court and arbitration directories, causes of action, regions, the curated statutes and the
research-notes seed (area names and method pages).
The pack is a tar of the folder, unchanged, under "<jurisdiction>/", plus "<jurisdiction>/pack.json".

build.py calls build_packs() for a release. Run this file alone to build only these packs:

  python3 scripts/practice.py --repo . --dist dist --version 2026.12.10
"""
import argparse, gzip, hashlib, io, json, os, tarfile

SCHEMA_VERSION = 1
TITLES = {"cn-mainland": "中国内地办案资料（法域档案、期限规则、节假日、文书模板和版式、审查清单、法院和仲裁机构名录、案由、行政区划、精选法规、研究笔记的领域和方法页）"}
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {".DS_Store", "README.md"}


def pack_files(folder):
    """Files of one jurisdiction folder as sorted (relative path, absolute path) pairs."""
    out = []
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            path = os.path.join(base, name)
            rel = os.path.relpath(path, folder).replace(os.sep, "/")
            # The folder's own README describes the repository tree; READMEs deeper down travel with their data.
            if name in SKIP_FILES and (name != "README.md" or "/" not in rel): continue
            out.append((rel, path))
    return out


def counts(folder):
    def load(rel):
        with open(os.path.join(folder, rel), encoding="utf-8") as f: return json.load(f)
    def has(rel): return os.path.exists(os.path.join(folder, rel))
    def names(rel, suffix): return [n for n in sorted(os.listdir(os.path.join(folder, rel))) if n.endswith(suffix)] if has(rel) else []
    out = {}
    if has("statutes/index.json"):
        index = load("statutes/index.json")["statutes"]
        out["statutes"], out["articles"] = len(index), sum(s.get("articleCount", 0) for s in index)
    rules = sum(len(load("deadlines/" + n).get("rules", [])) for n in names("deadlines", ".json"))
    if rules: out["deadlineRules"] = rules
    years = [n[-9:-5] for n in names("calendars", ".json")]
    if years: out["calendarYears"] = years
    for key, rel, suffix in (("templates", "templates", ".json"), ("documentStyles", "doc-styles", ".json"), ("reviewPacks", "review-packs", ".json")):
        if names(rel, suffix): out[key] = len(names(rel, suffix))
    for key, rel, field in (("courts", "courts.json", "courts"), ("courtCodes", "court-code-table-2015.json", "courts"),
                            ("arbitrationInstitutions", "arbitration-institutions.json", "institutions")):
        if has(rel): out[key] = len(load(rel)[field])
    if has("research-wiki/manifest.json"):
        wiki = load("research-wiki/manifest.json")
        # A page the manifest lists must be in the pack, or the app would offer a page it cannot open.
        for page in wiki["pages"]:
            if not has("research-wiki/" + page["file"]): raise SystemExit(f"research-wiki: missing {page['file']}")
        out["researchAreas"], out["researchPages"] = len(wiki["areas"]), len(wiki["pages"])
    return out


def build_packs(repo, dist, version, release_url):
    """Writes dist/practice-<jurisdiction>.tar.gz for every jurisdiction folder and returns the catalog entries."""
    root = os.path.join(repo, "jurisdictions")
    os.makedirs(dist, exist_ok=True)
    packs = []
    for jurisdiction in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        folder = os.path.join(root, jurisdiction)
        if not os.path.isdir(folder): continue
        pid, count = f"practice-{jurisdiction}", counts(folder)
        meta = json.dumps({"schemaVersion": SCHEMA_VERSION, "id": pid, "kind": "practice", "jurisdiction": jurisdiction,
                           "version": version, "counts": count}, ensure_ascii=False, indent=1).encode() + b"\n"
        entries = [("pack.json", meta)] + [(rel, open(path, "rb").read()) for rel, path in pack_files(folder)]
        buf = io.BytesIO()
        # Fixed order, times, owners and modes: the same tree always gives the same tar.
        # Plain ustar keeps readers simple; a path too long for it fails the build here.
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for rel, data in entries:
                info = tarfile.TarInfo(f"{jurisdiction}/{rel}")
                info.size, info.mtime, info.mode = len(data), 0, 0o644
                tar.addfile(info, io.BytesIO(data))
        raw = buf.getvalue()
        out = io.BytesIO()
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=9, mtime=0) as g: g.write(raw)
        data, name = out.getvalue(), pid + ".tar.gz"
        with open(os.path.join(dist, name), "wb") as f: f.write(data)
        packs.append({"id": pid, "kind": "practice", "jurisdiction": jurisdiction, "title": TITLES.get(jurisdiction, f"办案资料：{jurisdiction}"),
                      "version": version, "schemaVersion": SCHEMA_VERSION, "file": name, "url": release_url + name,
                      "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "rawSize": len(raw),
                      "rawSha256": hashlib.sha256(raw).hexdigest(), "counts": {**count, "files": len(entries)}})
    return packs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True); ap.add_argument("--dist", required=True); ap.add_argument("--version", required=True)
    args = ap.parse_args()
    built = build_packs(os.path.abspath(args.repo), os.path.abspath(args.dist), args.version,
                        f"https://github.com/zaenzhang/lexorder-law-data/releases/download/v{args.version}/")
    for p in built: print(p["file"], p["size"], p["sha256"], json.dumps(p["counts"], ensure_ascii=False))
