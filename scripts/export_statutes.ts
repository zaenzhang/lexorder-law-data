// Build statutes/ for the data repository from LawRefBook/Laws Markdown plus Lexorder's own historical versions.
import { mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { parseStatuteMarkdown, mergeStatuteParts, type ParsedStatute } from "./lexorder/statute-sources/markdown.js";
import { sourceMarkdownPath } from "./lexorder/statute-sources/registry.js";
const [root, commit, extraDir, out] = process.argv.slice(2);
const files: string[] = [];
const walk = (d: string) => { for (const e of readdirSync(d)) { if (e === ".git") continue; const p = join(d, e); statSync(p).isDirectory() ? walk(p) : files.push(p); } };
walk(root);
const note = "The source does not identify this edition's effective date; its publication date is recorded.";
const groups = new Map<string, ParsedStatute[]>(); const basis = new Map<string, "stated" | "publication">();
const skipped: any[] = [], failures: any[] = [];
for (const f of files.sort()) {
  const p = sourceMarkdownPath(relative(root, f)); if (!p) continue;
  const md = readFileSync(f, "utf8");
  try {
    const r = parseStatuteMarkdown(p, md, commit);
    const header = md.split("<!-- INFO END -->")[0];
    const single = (header.match(/\d{4}年\d{1,2}月\d{1,2}日/gu) ?? []).length <= 2 && !/修正|修订|修改/u.test(header);
    const unknown = r.statute.notes?.includes(note);
    const b = !unknown || (single && /自(?:公布|发布|颁布|印发)之日起(?:施行|实施|执行)/u.test(r.body)) ? "stated" : "publication";
    r.statute.notes = r.statute.notes?.filter(n => n !== note);
    basis.set(r.statute.id, b);
    (groups.get(r.statute.id) ?? groups.set(r.statute.id, []).get(r.statute.id)!).push(r);
  } catch (e: any) {
    (/No numbered statute articles/u.test(e.message) ? skipped : failures).push({ path: p, reason: e.message });
  }
}
const key = (t: string) => t.normalize("NFKC").replace(/[\s《》〈〉]/gu, "").replace(/^中华人民共和国/u, "");
const statutes: any[] = [];
for (const [id, g] of groups) {
  try { const s: any = mergeStatuteParts(g); s.effectiveFromBasis = basis.get(id); s.category = g[0].path.split("/")[0]; if (!s.notes?.length) delete s.notes; statutes.push(s); }
  catch (e: any) { failures.push(...g.map(x => ({ path: x.path, reason: e.message }))); }
}
const have = new Set(statutes.map(s => key(s.title) + "\0" + s.publishedOn));
let added = 0;
for (const f of readdirSync(extraDir)) {
  const s = JSON.parse(readFileSync(join(extraDir, f), "utf8"));
  if (have.has(key(s.title) + "\0" + s.publishedOn)) continue;
  s.sourceId = "lexorder"; s.effectiveFromBasis = "stated"; statutes.push(s); added++;
}
mkdirSync(out, { recursive: true });
const index: any[] = [];
for (const s of statutes.sort((a, b) => key(a.title).localeCompare(key(b.title), "zh") || a.publishedOn.localeCompare(b.publishedOn))) {
  const file = `${s.id}.json`;
  writeFileSync(join(out, file), JSON.stringify(s, null, 1) + "\n");
  const { articles, schemaVersion, ...meta } = s;
  index.push({ ...meta, file, articleCount: articles.length });
}
writeFileSync(join(out, "index.json"), JSON.stringify({ schemaVersion: 1, jurisdiction: "cn-mainland", statutes: index }, null, 1) + "\n");
writeFileSync(join(out, "import-report.json"), JSON.stringify({ sourceCommit: commit, skipped, failures }, null, 1) + "\n");
const pub = statutes.filter(s => s.effectiveFromBasis === "publication").length;
console.log({ statutes: statutes.length, articles: statutes.reduce((n, s) => n + s.articles.length, 0), addedHistorical: added, effectiveDateFromPublication: pub, skipped: skipped.length, failures: failures.length });
