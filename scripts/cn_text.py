"""Text rules for mainland Chinese legislation: article numbers, headings, names and dates.

Everything that knows about 第X条, 第X章, 一、… or 中华人民共和国 lives here, so the rest of the
build (version chains, digests, quality report) stays the same for every jurisdiction.
Only the Python standard library is used.
"""
import re

DIGITS = {c: i for i, c in enumerate("零一二三四五六七八九")}


def cn2int(text):
    text = text.replace("〇", "零").replace("两", "二")
    if text.isdigit(): return int(text)
    section = current = 0
    for ch in text:
        if ch in DIGITS: current = DIGITS[ch]
        elif ch == "十": section += (current or 1) * 10; current = 0
        elif ch == "百": section += (current or 1) * 100; current = 0
        elif ch == "千": section += (current or 1) * 1000; current = 0
        else: return 0
    return section + current


def name_key(title):
    t = re.sub(r"[\s　《》〈〉]", "", title).replace("(", "（").replace(")", "）")
    return re.sub(r"^中华人民共和国", "", t)


NUM = "〇零一二两三四五六七八九十百千0-9"
ART = re.compile(rf"^第([{NUM}]+)条(?:之([一二三四五六七八九十]+))?(.*)$", re.S)
HEAD = re.compile(rf"^第[{NUM}]+(分编|编|章|节)(?:[ 　\t]|$)")
RANK = {"编": 0, "分编": 1, "章": 2, "节": 3}

# Part headings of judicial interpretations and similar documents: "一、管辖" (chapter level) and
# "（一）担保合同与担保物权的效力" (section level, only under a part heading).
PART = re.compile(r"^([一二三四五六七八九十]+)、(.+)$")
SUBPART = re.compile(r"^（([一二三四五六七八九十]+)）(.+)$")
PART_START = re.compile(r"^([一二三四五六七八九十]+)、")
HEADING_STOP = re.compile(r"[，。；：！？,.;:!?]")
TRAILING_MARKS = re.compile(r"(?:\\|\*\*|[-]|\s)+$")
LEADING_MARKS = re.compile(r"^(?:\*\*)+")
SPACES = re.compile(r"[ 　\t\xa0]+")
CJK_GAP = re.compile(r"(?<=[\u3000-\u9fff\uff00-\uffef])[ 　\t\xa0]+(?=[\u3000-\u9fff\uff00-\uffef])")  # "附　则" -> "附则"
PART_RANK, SUBPART_RANK = 2, 3


def strip_line(raw):
    return re.sub(r"^[#>\s　]+", "", raw).strip()


def clean_heading(line):
    """"第一章　总　　则" -> "第一章 总则"."""
    m = re.match(rf"(第[{NUM}]+(?:分编|编|章|节))[ 　\t\xa0]*(.*)$", line)
    return f"{m.group(1)} {CJK_GAP.sub('', SPACES.sub(' ', m.group(2)))}".strip()


def heading_candidate(line):
    """(level, number, text) when the line has the form of a part (1) or sub-part (2) heading, else None.

    The text after the number must be at most 30 characters with no sentence punctuation (、 is allowed);
    trailing markup (\\, **, private-use characters) is ignored.
    """
    s = TRAILING_MARKS.sub("", LEADING_MARKS.sub("", line)).strip()
    for level, pattern in ((1, PART), (2, SUBPART)):
        m = pattern.match(s)
        if not m: continue
        title = m.group(2).strip()
        n = cn2int(m.group(1))
        if n and title and len(title) <= 30 and not HEADING_STOP.search(title):
            return level, n, SPACES.sub(" ", CJK_GAP.sub("", s))
    return None


def _closes_list(lines, n):
    """True when one of the lines (the article so far) is an item numbered n - 1 in the 一、二、 style."""
    for line in lines:
        m = PART_START.match(LEADING_MARKS.sub("", line))
        if m and cn2int(m.group(1)) == n - 1: return True
    return False


def _scan(lines):
    """First pass: the existing article rules. Returns one (line, kind, data) per non-empty line, kind being
    head (第X编/章/节), article (a new article starts here), text, or appendix. Numbering that runs
    backwards ends the article list."""
    out, last, done = [], None, False
    for raw in lines:
        line = strip_line(raw)
        if not line: continue
        if done: out.append((line, "appendix", None)); continue
        h = HEAD.match(line)
        if h and len(line) < 60:
            out.append((line, "head", RANK[h.group(1)])); continue
        m = ART.match(line)
        if m:
            key = (cn2int(m.group(1)), cn2int(m.group(2)) if m.group(2) else 0)
            rest = m.group(3)
            spaced = rest[:1] in (" ", "　", "\t", "")
            follows = (last is None and key == (1, 0)) or (last is not None and (key == (last[0] + 1, 0) or key == (last[0], last[1] + 1)))
            if key[0] and (follows or (spaced and (last is None or key > last))):
                out.append((line, "article", (key, m.group(1), m.group(2), rest))); last = key; continue
            if key[0] and spaced and last is not None and key <= last and key[0] <= 3:
                done = True; out.append((line, "appendix", None)); continue  # a second document (附件、被引用的条文) starts here
        out.append((line, "text", None))
    return out


def section_headings(events):
    """Second step: which text lines are part headings. Returns {event index: (rank, heading)}.

    * Not used when the document already has 第X编/章/节 headings.
    * A part heading ("一、…") stands right before a new article, or right before a sub-part heading that
      stands right before a new article. Part numbers must increase (gaps are allowed, sources sometimes
      lose "一、"); a number that does not increase drops only that line. A line is also dropped when the
      article it would close already has an item numbered one less ("一、…；二、…" lists).
      Fewer than two part headings in the whole document: none are used.
    * A sub-part heading ("（一）…") counts only under a part heading, stands right before a new article,
      and is numbered (一), (二), … in order, starting again under each part heading.
    """
    if any(kind == "head" for _, kind, _ in events): return {}
    cand = {}
    for i, (line, kind, _) in enumerate(events):
        if kind == "text":
            c = heading_candidate(line)
            if c: cand[i] = c
    if not cand: return {}

    def article_at(i): return i < len(events) and events[i][1] == "article"

    def closes_list(i, n):
        before = []
        for k in range(i - 1, -1, -1):
            if events[k][1] != "text": break
            before.append(events[k][0])
        return _closes_list(before, n)

    parts, last = [], 0
    for i in sorted(cand):
        level, n, _ = cand[i]
        if level != 1: continue
        if not (article_at(i + 1) or (cand.get(i + 1, (0,))[0] == 2 and article_at(i + 2))): continue
        if n <= last or closes_list(i, n): continue
        parts.append(i); last = n
    if len(parts) < 2: return {}
    marks = {i: (PART_RANK, cand[i][2]) for i in parts}
    for start, end in zip(parts, parts[1:] + [len(events)]):
        expect = 1
        for i in range(start + 1, end):
            c = cand.get(i)
            if c and c[0] == 2 and c[1] == expect and article_at(i + 1):
                marks[i] = (SUBPART_RANK, c[2]); expect += 1
    return marks


def split_articles(lines):
    """Split body lines into (preamble, articles, appendix). Headings become each article's "chapter"
    ("第一编 总则 / 第一章 基本规定", or "三、关于担保物权 / （一）担保合同与担保物权的效力")."""
    events = _scan(lines)
    marks = section_headings(events)
    preamble, articles, appendix, path = [], [], [], [None] * 4
    for i, (line, kind, data) in enumerate(events):
        if kind == "appendix": appendix.append(line); continue
        if kind == "head":
            r = data; path[r] = clean_heading(line); path[r + 1:] = [None] * (3 - r); continue
        if i in marks:
            r, heading = marks[i]; path[r] = heading; path[r + 1:] = [None] * (3 - r); continue
        if kind == "article":
            key, num, sub, rest = data
            label = f"第{num}条" + (f"之{sub}" if sub else "")
            art = {"number": key[0], "label": label, "text": (label + " " + rest.strip()).strip()}
            if key[1]: art["subNumber"] = key[1]
            chapter = " / ".join(p for p in path if p)
            if chapter: art["chapter"] = chapter
            articles.append(art); continue
        if articles: articles[-1]["text"] += "\n" + line
        else: preamble.append(line)
    return preamble, articles, appendix


def leaked_headings(doc):
    """Heading lines that ended up in the text: the last line of an article (or of the preamble) that has the
    form of a part heading, does not close a 一、二、 list and is followed by another article. Used by the
    quality report."""
    arts = doc.get("articles") or []
    blocks = [a["text"].split("\n")[1:] for a in arts[:-1]]
    if arts and doc.get("preamble"): blocks.append(doc["preamble"])
    n = 0
    for lines in blocks:
        c = heading_candidate(lines[-1]) if lines else None
        if c and c[0] == 1 and not _closes_list(lines[:-1], c[1]): n += 1
    return n


def effective(published, stated, text):
    """Return (effectiveFrom, basis)."""
    if stated: return stated, "stated"
    tail = text[-1500:]
    m = re.findall(r"自(\d{4})年(\d{1,2})月(\d{1,2})日起(?:施行|实施|执行|生效|试行)", tail)
    if m: return "%04d-%02d-%02d" % tuple(int(x) for x in m[-1]), "stated"
    if re.search(r"自(?:公布|发布|颁布|印发|通过)之日起(?:施行|实施|执行|生效|试行)", tail): return published, "stated"
    return published, "publication"
