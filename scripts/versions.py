"""Version chains and validity intervals for statute rows. Nothing here depends on the jurisdiction.

A row is one version of a document: a dict with title, publishedOn, effectiveFrom, effectiveFromBasis,
level, region, structure and optionally effectiveTo, effectiveToBasis and repealedBy, plus "_name", the
jurisdiction's name key (for mainland China: the title without 中华人民共和国, blanks and book-title marks).
Versions of one document form a chain keyed by (region, name key); documents that only amend or repeal
others, and documents without numbered articles, are kept out of chains (see docs/schema.md).

effectiveTo is exclusive: the first day, in the jurisdiction's local calendar, on which the version no
longer applies.
"""

FROM_BASIS = ("stated", "publication", "inherited")
TO_BASIS = ("source", "curated", "repeal", "next-version")


def chain_key(row):
    return (row.get("region") or "", row["_name"])


def position(row):
    return (row["publishedOn"], row["effectiveFrom"])


def apply_curated(rows, curated):
    """Dates maintained by hand (jurisdictions/<code>/statutes) win over the sources for the same document
    and publication date. curated: dicts with _name, publishedOn, effectiveFrom, effectiveTo?, versionKind?,
    file. A consolidation that was never published as such (versionKind "consolidated") gives way to the
    published text of the same day. Returns the number of rows changed."""
    by_key = {}
    for c in curated: by_key.setdefault((c["_name"], c["publishedOn"]), []).append(c)
    changed = 0
    for row in rows:
        if row.get("region"): continue
        found = by_key.get((row["_name"], row["publishedOn"]))
        if not found: continue
        if len(found) > 1: found = [c for c in found if c.get("versionKind") != "consolidated"] or found
        if len({(c["effectiveFrom"], c.get("effectiveTo")) for c in found}) > 1:
            raise SystemExit(f"curated dates disagree for {row['title']} {row['publishedOn']}: " + ", ".join(c["file"] for c in found))
        c = found[0]
        before = (row["effectiveFrom"], row.get("effectiveTo"))
        row["effectiveFrom"], row["effectiveFromBasis"] = c["effectiveFrom"], "stated"
        if c.get("effectiveTo"):
            row["effectiveTo"], row["effectiveToBasis"] = c["effectiveTo"], "curated"
            row.pop("repealedBy", None)
        row["_curated"] = c["file"]
        changed += before != (row["effectiveFrom"], row.get("effectiveTo"))
    return changed


def build_chains(rows, excluded):
    """{(region, name key): rows sorted by publication, then effective date}. excluded(row) keeps a row out."""
    chains = {}
    for row in rows:
        if excluded(row): continue
        chains.setdefault(chain_key(row), []).append(row)
    for members in chains.values(): members.sort(key=lambda r: (r["publishedOn"], r["effectiveFrom"], r["id"]))
    return chains


def fix_consolidated(chains):
    """A consolidated text often repeats the original act's commencement date. When a version's
    effectiveFrom is before its publication and equals the effectiveFrom of an earlier version in the same
    chain, it is replaced by the publication date (basis "publication"); the old value is kept in
    originalEffectiveFrom. Curated rows are left alone. Returns the rows changed."""
    changed = []
    for members in chains.values():
        snapshot = [(r["publishedOn"], r["effectiveFrom"]) for r in members]
        for row in members:
            if row.get("_curated") or row["effectiveFrom"] >= row["publishedOn"]: continue
            if any(p < row["publishedOn"] and e == row["effectiveFrom"] for p, e in snapshot):
                row["originalEffectiveFrom"] = row["effectiveFrom"]
                row["effectiveFrom"], row["effectiveFromBasis"] = row["publishedOn"], "publication"
                changed.append(row)
    return changed


def mark_inherited(chains, levels):
    """The first version of a chain that still takes effect before it was published carries a date
    inherited from an earlier text that is not in the data: basis "inherited", for the given levels only
    (elsewhere a retroactive commencement date is plausible). Returns the rows changed."""
    changed = []
    for members in chains.values():
        head = members[0]["publishedOn"]
        for row in members:
            if row["publishedOn"] != head: break
            if (not row.get("_curated") and row["level"] in levels and row["effectiveFrom"] < row["publishedOn"]
                    and row["effectiveFromBasis"] == "stated"):
                row["effectiveFromBasis"] = "inherited"; changed.append(row)
    return changed


def apply_repeals(chains, repeals):
    """Repeals listed by hand (extra/repeals.json) end the last version of a chain. Fails when the document
    has no chain, when its last version is more than one row, or when a version follows the repeal.
    Returns the rows changed."""
    changed = []
    for rep in repeals:
        key = (rep.get("region") or "", rep["_name"])
        members = chains.get(key)
        if not members: raise SystemExit(f"extra/repeals.json: no versions of {rep['title']}")
        last = position(members[-1])
        tail = [r for r in members if position(r) == last]
        if any(r["publishedOn"] >= rep["effectiveTo"] or r["effectiveFrom"] >= rep["effectiveTo"] for r in members):
            raise SystemExit(f"extra/repeals.json: {rep['title']} has a version on or after the repeal date {rep['effectiveTo']}")
        if len(tail) > 1: raise SystemExit(f"extra/repeals.json: {rep['title']} matches {len(tail)} rows of the same version")
        r = tail[0]
        if not r.get("effectiveTo"):
            r["effectiveTo"], r["effectiveToBasis"], r["repealedBy"] = rep["effectiveTo"], "repeal", rep["repealedBy"]
            changed.append(r)
    return changed


def apply_repeal_clauses(chains, repeals):
    """Repeals read from the texts themselves (scripts/repeals.py) end the last version of the named document,
    every copy of it. Skipped when the data does not have that document, when it already ended, or when a version was published
    after the repeal: a clause is weaker evidence than a date from the sources. Returns the rows changed."""
    changed = []
    for rep in repeals:
        members = chains.get((rep.get("region") or "", rep["_name"]))
        if not members: continue
        if rep.get("same"):  # an unnumbered edition that ends its predecessor; assign_next_version does the numbered ones
            members = [r for r in members if r["publishedOn"] < rep["publishedOn"]]
            if not members or members[-1].get("structure") != "unnumbered": continue
        tail = [r for r in members if position(r) == position(members[-1])]
        if tail[0]["publishedOn"] >= min(rep["publishedOn"], rep["effectiveTo"]) or tail[0]["effectiveFrom"] >= rep["effectiveTo"]: continue
        ended = next((r for r in tail if r.get("effectiveTo")), None)
        for r in tail:
            if r.get("effectiveTo"): continue
            r["effectiveTo"], r["effectiveToBasis"], r["repealedBy"] = rep["effectiveTo"], "repeal", rep["repealedBy"]
            if ended: r.update({k: ended[k] for k in ("effectiveTo", "effectiveToBasis", "repealedBy") if k in ended})
            changed.append(r)
    return changed


def assign_next_version(chains):
    """effectiveTo of a version without one = effectiveFrom of the next version in the chain that takes
    effect strictly later. Versions taking effect on the same day share the interval; readers take the
    latest published. Returns the rows changed."""
    changed = []
    for members in chains.values():
        for i, row in enumerate(members):
            if row.get("effectiveTo"): continue
            nxt = next((m["effectiveFrom"] for m in members[i + 1:] if m["effectiveFrom"] > row["effectiveFrom"]), None)
            if nxt:
                row["effectiveTo"], row["effectiveToBasis"] = nxt, "next-version"; changed.append(row)
    return changed


def check(rows):
    """effectiveTo must be after effectiveFrom, and the bases must be known values."""
    bad = []
    for r in rows:
        if r.get("effectiveFromBasis") not in FROM_BASIS: bad.append(f"{r['id']}: effectiveFromBasis {r.get('effectiveFromBasis')}")
        if r.get("effectiveTo"):
            if r.get("effectiveToBasis") not in TO_BASIS: bad.append(f"{r['id']}: effectiveToBasis {r.get('effectiveToBasis')}")
            if not r["effectiveTo"] > r["effectiveFrom"]: bad.append(f"{r['id']} {r['title']}: effectiveTo {r['effectiveTo']} <= effectiveFrom {r['effectiveFrom']}")
        elif r.get("effectiveToBasis") or r.get("repealedBy"): bad.append(f"{r['id']}: basis without effectiveTo")
    if bad: raise SystemExit("validity dates:\n  " + "\n  ".join(bad[:50]))


def interval_conflicts(members):
    """Rows whose interval overlaps a row at another position of the same chain."""
    out = set()
    for i, a in enumerate(members):
        for b in members[i + 1:]:
            if position(a) == position(b): continue
            if a["effectiveFrom"] < (b.get("effectiveTo") or "9999") and b["effectiveFrom"] < (a.get("effectiveTo") or "9999"):
                out.add(a["id"]); out.add(b["id"])
    return out
