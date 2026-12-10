"""Catalog fields that tell clients whether a pack really changed: contentSha256 and updatedIn.

contentSha256 is a digest of a pack's logical content, so that the same data gives the same value on any
machine and in any release, whatever the SQLite build, gzip or release version:
  * SQLite packs: the schema (sqlite_master), the pack's schemaVersion and every row of every table, read
    in primary-key order and written as canonical JSON. The meta rows version and pack are left out, and
    the source commit inside .../blob/<commit>/... URLs is masked.
  * tar packs: every file in path order with its path; the caller strips release-specific fields first
    (pack.json's version, the source commit of reference tables).
updatedIn is the release in which a pack's content last changed, found by comparing contentSha256 with
the catalog.json of the last released tag.
Only the Python standard library is used.
"""
import hashlib, json, re, sqlite3, subprocess

BLOB_COMMIT = re.compile(r"/blob/[0-9a-f]{7,40}/")
NOTES_URL = "https://github.com/zaenzhang/lexorder-law-data/releases/tag/v{version}"
CONTENT_DIGEST = "contentSha256 v1"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _cell(v):
    if isinstance(v, str): return BLOB_COMMIT.sub("/blob/-/", v)
    if isinstance(v, bytes): return {"hex": v.hex()}
    return v


def sqlite_sha256(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        h = hashlib.sha256()
        def feed(value): h.update(canonical(value).encode("utf-8") + b"\n")
        feed(CONTENT_DIGEST)
        tables = []
        for kind, name, table, sql in db.execute("select type, name, tbl_name, sql from sqlite_master where name not like 'sqlite_%' order by type, name"):
            feed(["schema", kind, name, table, sql])
            if kind == "table": tables.append(name)
        meta = dict(db.execute("select key, value from meta")) if "meta" in tables else {}
        feed(["schemaVersion", meta.get("schemaVersion")])
        for table in tables:
            cols = db.execute(f'pragma table_info("{table}")').fetchall()  # cid, name, type, notnull, default, pk
            names = [c[1] for c in cols]
            order = [c[1] for c in sorted(cols, key=lambda c: c[5]) if c[5]] or names
            feed(["table", table, names])
            query = f'select * from "{table}" order by ' + ", ".join(f'"{c}"' for c in order)
            for row in db.execute(query):
                if table == "meta" and row[0] in ("version", "pack"): continue
                feed([_cell(v) for v in row])
        return h.hexdigest()
    finally:
        db.close()


def json_without(data, *paths):
    """Canonical JSON bytes of a JSON file with the given key paths removed, e.g. ("version",), ("source", "commit")."""
    value = json.loads(data)
    for p in paths:
        node = value
        for k in p[:-1]: node = node.get(k) if isinstance(node, dict) else None
        if isinstance(node, dict): node.pop(p[-1], None)
    return canonical(value).encode("utf-8")


def files_sha256(entries):
    """entries: (path, bytes) pairs, already stripped of release-specific fields."""
    h = hashlib.sha256()
    h.update(canonical(CONTENT_DIGEST).encode("utf-8") + b"\n")
    for path, data in sorted(entries):
        h.update(canonical([path, len(data)]).encode("utf-8") + b"\n" + data + b"\n")
    return h.hexdigest()


def previous_catalog(repo, version):
    """(tag, catalog) of the latest released tag older than version, or (None, None). Versions are
    zero-padded, so text order is release order (2026.12.12 < 2026.12.12.1 < 2026.12.13)."""
    try:
        tags = subprocess.run(["git", "-C", repo, "tag", "--list", "v*"], capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return None, None
    older = sorted(t for t in tags if t[1:] < version)
    if not older: return None, None
    shown = subprocess.run(["git", "-C", repo, "show", f"{older[-1]}:catalog.json"], capture_output=True, check=True).stdout
    return older[-1], json.loads(shown.decode("utf-8"))


def require_previous(repo, version, first_release):
    tag, catalog = previous_catalog(repo, version)
    if catalog is None and not first_release:
        raise SystemExit(f"No released tag older than v{version} in {repo}, so updatedIn cannot be computed. "
                         "Run `git fetch --tags` and build again (pass --first-release only for the very first release).")
    return tag, catalog


def set_updated_in(entries, previous, version):
    """updatedIn = previous release's updatedIn (or version) when contentSha256 is unchanged, else this
    version; never later than this version."""
    prev = {p["id"]: p for p in (previous or {}).get("packs", []) + (previous or {}).get("practice", [])}
    for e in entries:
        p = prev.get(e["id"])
        if p and p.get("contentSha256") and p["contentSha256"] == e["contentSha256"]:
            e["updatedIn"] = min(p.get("updatedIn") or p["version"], version)
        else:
            e["updatedIn"] = version


def take_committed(entries, committed):
    """Release builds: every pack must have the contentSha256 written in the committed catalog.json, whose
    updatedIn is then used. Raises SystemExit listing the packs that differ."""
    known = {p["id"]: p for p in committed.get("packs", []) + committed.get("practice", [])}
    bad = []
    for e in entries:
        p = known.get(e["id"])
        if not p or p.get("contentSha256") != e["contentSha256"]:
            bad.append(f"{e['id']}: built {e['contentSha256']}, committed {p.get('contentSha256') if p else 'missing'}")
        else:
            e["updatedIn"] = p["updatedIn"]
    extra = sorted(set(known) - {e["id"] for e in entries})
    if extra: bad.append("committed but not built: " + ", ".join(extra))
    if bad: raise SystemExit("Packs differ from the committed catalog.json; rebuild and commit first:\n  " + "\n  ".join(bad))


def order_entry(e):
    """Catalog entry with updatedIn after version and contentSha256 after rawSha256."""
    out = {}
    for k, v in e.items():
        if k in ("updatedIn", "contentSha256"): continue
        out[k] = v
        if k == "version" and "updatedIn" in e: out["updatedIn"] = e["updatedIn"]
        if k == "rawSha256" and "contentSha256" in e: out["contentSha256"] = e["contentSha256"]
    return out
