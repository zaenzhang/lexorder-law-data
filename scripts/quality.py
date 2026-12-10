"""Quality report for the statute rows of one jurisdiction (dist/quality.json). Nothing here depends on the
jurisdiction; text checks that do (heading lines left in article text) are passed in.
"""
import versions


def _count(rows, pred):
    return sum(1 for r in rows if pred(r))


def _by(rows, field, pred=lambda r: True):
    out = {}
    for r in rows:
        if pred(r):
            k = r.get(field) or "none"
            out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


def statute_report(rows, chains, leaked):
    """rows: statute rows of one scope; chains: {key: members} restricted to those rows; leaked(row) counts
    heading lines left in a row's text."""
    groups = {}
    for r in rows: groups.setdefault((r.get("region") or "", r["_name"], r["publishedOn"]), []).append(r)
    dup = [g for g in groups.values() if len(g) > 1]
    conflicts = set()
    for members in chains.values(): conflicts |= versions.interval_conflicts(members)
    in_chains = sum(len(m) for m in chains.values())
    return {
        "statutes": len(rows),
        "missingValidity": _count(rows, lambda r: not r.get("validity")),
        "byValidity": _by(rows, "validity"),
        "effectiveFromBasis": _by(rows, "effectiveFromBasis"),
        "publicationDateOnly": _count(rows, lambda r: r.get("effectiveFromBasis") == "publication" and not r.get("originalEffectiveFrom")),
        "consolidatedTextDates": _count(rows, lambda r: bool(r.get("originalEffectiveFrom"))),
        "effectiveBeforePublication": _by(rows, "effectiveFromBasis", lambda r: r["effectiveFrom"] < r["publishedOn"]),
        "sameNameSameDate": {"groups": len(dup), "rows": sum(len(g) for g in dup)},
        "intervalConflicts": len(conflicts),
        "effectiveTo": _by(rows, "effectiveToBasis", lambda r: bool(r.get("effectiveTo"))),
        "changedWithoutEffectiveTo": _by(rows, "validity", lambda r: r.get("validity") in ("已修改", "已废止") and not r.get("effectiveTo")),
        "leakedHeadingLines": sum(leaked(r) for r in rows),
        "duplicateArticleNumbers": _count(rows, lambda r: len({(a["number"], a.get("subNumber", 0)) for a in r.get("articles", [])}) < len(r.get("articles", []))),
        "chains": {"chains": len(chains), "withSeveralVersions": sum(1 for m in chains.values() if len({versions.position(r) for r in m}) > 1),
                   "rowsInChains": in_chains, "rowsOutsideChains": len(rows) - in_chains},
    }


DESCRIPTION = {
    "statutes": "件数",
    "missingValidity": "来源没有标注时效（validity）的件数",
    "byValidity": "按时效分",
    "effectiveFromBasis": "施行日期的依据：stated 写明，publication 暂记为公布日期，inherited 沿用了没有收录的更早文本的施行日",
    "publicationDateOnly": "只有公布日期（来源没写施行日期）",
    "consolidatedTextDates": "汇编文本沿用原法施行日、已改记为公布日期的件数（原值在 originalEffectiveFrom）",
    "effectiveBeforePublication": "施行日期仍早于公布日期的件数，按依据分",
    "sameNameSameDate": "同名、同公布日期的重复：组数和件数",
    "intervalConflicts": "同一版本链里施行区间与其他版本重叠的件数（同一天施行的多个版本以最晚公布者为准）",
    "effectiveTo": "有失效日期的件数，按依据分：source 来源写明，curated 律迹整理，repeal 废止记录（extra/repeals.json），next-version 下一版本的施行日",
    "changedWithoutEffectiveTo": "标为已修改、已废止但没有失效日期的件数",
    "leakedHeadingLines": "混进条文末尾的标题行",
    "duplicateArticleNumbers": "有重复条号的件数",
    "chains": "版本链：链数、含多个版本的链数、链内件数、不进链的件数（修改或废止决定、没有条号的文件）",
}
