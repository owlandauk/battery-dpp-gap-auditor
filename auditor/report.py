from base64 import b64encode
from .requests_csv import checklist
from .evidence import evidence_graph, impact
from collections import Counter
from html import escape as esc

ORDER = ["Conflict", "Invalid", "Missing", "Review", "Future", "Present", "Optional"]


def document_panel(report):
    fields = report["fields"]
    files = sorted({e["document"] for f in fields.values() for e in f["evidence"]})
    if not files:
        return ""
    graph = evidence_graph(report)
    items = []
    for filename in files:
        effects = impact(graph, filename)
        groups = []
        for key, label in [("loses_support", "Lose support"),
                           ("still_supported", "Other evidence remains"),
                           ("needs_review", "Already disputed or invalid")]:
            names = [esc(fields[k]["label"]) for k in effects[key]]
            groups.append(f"<li><strong>{label} ({len(names)})</strong> · {', '.join(names) or '—'}</li>")
        count = len(effects["loses_support"])
        items.append(f"<details><summary>{esc(filename)} · {count} would lose support</summary>"
                     f"<ul>{''.join(groups)}</ul></details>")
    return (f'<details class="impact"><summary>Document impact · {len(files)} files</summary>'
            '<p>What if a document and its identical copies were withdrawn? '
            'This preview leaves the audit unchanged.</p>' + "".join(items) + "</details>")


def render(report):
    fields = report["fields"]
    counts = Counter(v["status"] for v in fields.values())
    cards = "".join(f'<button class="{s}" data-filter="{s}">{s}<b>{counts[s]}</b></button>'
                    for s in ORDER if counts[s])
    rows = []
    for key, f in sorted(fields.items(), key=lambda item: ORDER.index(item[1]["status"])):
        status, unit = f["status"], esc(f["unit"])
        evidence = []
        for e in f["evidence"]:
            normalized = e["normalized"]
            value = f" → {esc(normalized)} {unit}" if unit and normalized is not None else ""
            kind = "number" if unit else "text"
            evidence.append(f'<div><span class="{kind}">{esc(e["raw"])}{value}</span>'
                            f'<small>{esc(e["source"])}</small></div>')
        hint = {"Missing": "Request supplier evidence", "Conflict": "Reconcile sources",
                "Invalid": "Check type, unit or range", "Review": "Confirm applicability",
                "Future": "Plan collection", "Optional": "No action"}.get(status, "")
        if key == "recycledLi":
            hint += " · Earliest 18 Aug 2028, subject to Article 8(1)"
        if f["issues"] and evidence:
            hint += "<details><summary>SHACL</summary>" + esc(" ".join(f["issues"])) + "</details>"
        rows.append(f"""<tr data-status="{status}"><td><strong>{esc(f['label'])}</strong>
        <small>{esc(f['reference'])} · {f['timing']} {unit}</small></td>
        <td><span class="badge {status}">{status}</span><small>{hint}</small></td>
        <td>{''.join(evidence) or '—'}</td></tr>""")
    warnings = "".join(f"<li>{esc(w)}</li>" for w in report["warnings"])
    model = fields["model"]
    title = esc(model["evidence"][0]["raw"]) if model["status"] == "Present" else "EV battery"
    required = [s for s in fields.values() if s["timing"] == "Required"]
    ready = sum(s["status"] == "Present" for s in required)
    total = len(required)
    percentage = round(100 * ready / total) if total else 0
    progress = f"{percentage}%" if total else "N/A"
    export = b64encode(checklist(report).encode("utf-8-sig")).decode()
    download = (f'<a download="requests.csv" href="data:text/csv;base64,{export}">'
                f'↓ &nbsp; Supplier checklist <span class="number">({total-ready})</span></a>' if total > ready else "")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Passport gap report</title><style>{STYLE}</style>
<main><header><div class="brand"><i></i> Battery DPP <em>/</em> Gap Auditor</div>
<small>EV BATTERY &nbsp; / &nbsp; {report['as_of']}</small></header>
<article><div><div class="eyebrow">EVIDENCE REVIEW</div>
<h1>{title}</h1><p>Draft SHACL check <strong>{'passed' if report['conforms'] else 'failed'}</strong>
 · {report['extraction']} extraction</p>{download}</div>
<aside><div class="ring" style="--pct:{percentage}%"><b>{progress}</b></div>
<div><strong>{ready} of {total} required fields</strong>
<p>{'With accepted evidence' if total else 'No fields due on this date'}</p>
<small>Local screening profile</small></div></aside></article>
<nav><button data-filter="All" aria-pressed="true">All fields<b>{len(fields)}</b></button>{cards}</nav>
{document_panel(report)}
<div class="tools"><h2>Evidence register</h2>
<input type="search" aria-label="Search evidence" placeholder="Search fields, files or values">
<output aria-live="polite">{len(fields)} fields</output></div>
<section><table><thead><tr><th>Data point</th><th>Finding</th><th>Supplier evidence</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table><p id="empty" hidden>No matching fields. Clear the search or change the filter.</p></section>
<details><summary>Extraction notes ({len(report['warnings'])})</summary><ul>{warnings}</ul></details>
<footer>Conflicting and invalid values are withheld from the draft. The checklist covers required gaps only.
Profile based on <a href="https://eur-lex.europa.eu/eli/reg/2023/1542/oj">Regulation (EU) 2023/1542</a>,
Annexes VI and XIII. Passport start 18 Feb 2027. Article 8 depends on delegated legislation and composition.
Presence does not establish accuracy or legal compliance. Internal report contains supplier data.</footer></main>
<script>{SCRIPT}</script></html>"""


SCRIPT = """
const buttons=document.querySelectorAll('button'), search=document.querySelector('input');
let filter='All';
function update(){
  let count=0;
  const query=search.value.trim().toLowerCase();
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));
  document.querySelectorAll('tbody tr').forEach(row=>{
    row.hidden=(filter!=='All' && row.dataset.status!==filter) ||
      !row.textContent.toLowerCase().includes(query);
    if(!row.hidden) count++;
  });
  document.querySelector('output').textContent=count+(count===1?' field':' fields');
  document.querySelector('#empty').hidden=count>0;
}
buttons.forEach(b=>b.onclick=()=>{filter=b.dataset.filter;update()});
search.oninput=update;
"""

STYLE = """
/* Local digits keep mixed labels and model identifiers aligned. */
@font-face {
  font-family: AuditDigits;
  src: local("SF Mono"),local("Menlo"),local("Consolas"),local("DejaVu Sans Mono");
  unicode-range: U+0030-0039,U+0025;
}
:root {
  --ink:#1A1D21; --muted:#6B7280; --line:#E5E7EB; --paper:#FAFAF9;
  --dark:#0F2E2B; --accent:#34D399;
  --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
}
* { box-sizing:border-box }
body {
  margin:0; color:var(--ink); background:#F7F7F5;
  font:14px/1.5 AuditDigits,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
}
main { max-width:1080px; margin:auto; padding:0 24px 24px; overflow-wrap:anywhere }
header,article,aside,.brand,.tools { display:flex; align-items:center; gap:16px }
header,article { justify-content:space-between; flex-wrap:wrap }
header { padding:16px 0 }
.brand { font-weight:600; gap:10px }
.brand em { color:var(--muted); font-style:normal; font-weight:400 }
.brand i {
  position:relative; width:21px; height:12px; border:1.5px solid currentColor;
  border-radius:3px; padding:2px; background:linear-gradient(90deg,currentColor 70%,transparent 70%) content-box;
}
.brand i:after { content:""; position:absolute; width:2px; height:5px; top:50%; transform:translateY(-50%); right:-4px; background:currentColor }
small,output,footer { display:block; font-size:12px; color:var(--muted) }
header small,output,td:first-child small,td:last-child small,.number,.ring b,button b { font-family:var(--mono) }
.number { font-size:13px }
article { background:var(--dark); color:#fff; border-radius:8px; padding:24px; gap:24px }
article>* { min-width:0 }
.eyebrow { color:var(--accent); font-size:11px; font-weight:600; letter-spacing:.12em; text-transform:uppercase }
h1 { margin:4px 0; font-size:40px; line-height:1.15; font-weight:700; letter-spacing:-.03em }
article p { margin:0; color:#fff; opacity:.86 }
article a {
  display:inline-block; padding:8px 16px; margin-top:16px; border-radius:6px;
  color:var(--dark); background:var(--accent); text-decoration:none; font-weight:600;
}
article a:hover { background:#2DC28C }
aside { gap:24px }
aside strong { font-weight:600; font-size:16px }
aside p { margin-top:4px }
aside small { color:#fff; opacity:.7; margin-top:4px }
.ring {
  width:120px; height:120px; flex:none; border-radius:50%; padding:10px;
  background:conic-gradient(var(--accent) var(--pct),rgba(255,255,255,.16) 0);
}
.ring b {
  display:grid; place-items:center; height:100%; background:var(--dark); border-radius:50%;
  font-size:28px; font-weight:700;
}
nav { display:grid; grid-auto-flow:column; grid-auto-columns:minmax(0,1fr); gap:16px; margin:16px 0 }
button,summary { cursor:pointer }
button,input { font:inherit; color:inherit; background:white; border:1px solid var(--line); border-radius:6px }
button,th {
  font-size:12px; text-transform:uppercase; letter-spacing:.04em;
  color:var(--muted); font-weight:600;
}
button { border-radius:8px; padding:12px 16px; text-align:left; overflow-wrap:normal }
button:hover { border-color:var(--muted) }
button[aria-pressed=true] { border:1.5px solid var(--ink); background:#F3F4F6 }
button b { display:block; font-size:28px; font-weight:600; line-height:1.2; margin-top:4px; color:var(--tone,var(--ink)) }
.Conflict { --tone:#B42318; --wash:#FEF3F2 }
.Invalid { --tone:#B54708; --wash:#FFFAEB }
.Missing { --tone:#93370D; --wash:#FFF6E5 }
.Future,.Review { --tone:#175CD3; --wash:#EFF8FF }
.Present { --tone:#067647; --wash:#ECFDF3 }
.badge {
  display:inline-block; border-radius:999px; padding:2px 9px; font-size:12px;
  font-weight:600; color:var(--tone,var(--ink)); background:var(--wash,#F3F4F6);
}
main>details,section { background:white; border:1px solid var(--line); border-radius:8px }
main>details { margin-top:16px; padding:12px 16px }
main>details>summary { font-weight:600 }
.impact details { padding-top:12px; margin-top:12px; border-top:1px solid var(--line); font-family:var(--mono); font-size:13px }
.impact ul { font-family:inherit }
summary::marker { color:var(--muted) }
.tools { margin:24px 0 16px; flex-wrap:wrap }
h2 { font-size:18px; font-weight:600; letter-spacing:-.02em; margin:0 auto 0 0 }
input { width:280px; max-width:100%; padding:8px 12px }
input::placeholder { color:var(--muted) }
output { min-width:9ch; text-align:right }
section { overflow:auto }
table { border-collapse:collapse; text-align:left; width:100%; table-layout:fixed }
th,td { padding:12px 16px; vertical-align:top }
th { background:var(--paper); border-bottom:1px solid var(--line) }
th:first-child { width:31% }
th:nth-child(2) { width:28% }
tbody tr+tr { border-top:1px solid #EAECF0 }
tbody tr:hover { background:var(--paper) }
td strong { font-size:14px; font-weight:600 }
td small:not(:empty),td details { margin-top:4px }
td div+div { margin-top:8px; padding-top:8px; border-top:1px dashed var(--line) }
#empty { padding:16px; margin:0 }
footer { margin-top:24px }
footer a { color:inherit }
@media (max-width:900px) {
  nav { gap:8px }
  button { padding:12px 8px }
}
@media (width < 720px) {
  nav { grid-auto-flow:row; grid-template-columns:repeat(3,minmax(0,1fr)) }
  article { padding:16px }
  aside { gap:16px; flex-wrap:wrap }
  aside>div:last-child { flex:1 1 124px }
  h2 { width:100% }
  input { flex:1; min-width:0 }
  thead { display:none }
  table,tbody,tr:not([hidden]),td { display:block; width:100% }
  td+td { padding-top:0 }
}
@media (max-width:380px) {
  button { padding:12px 2px; text-align:center; letter-spacing:.04em; overflow-wrap:anywhere }
  .brand { gap:8px }
}
@media print {
  nav,.tools,article a,#empty { display:none }
  tr[hidden] { display:table-row }
  tr { break-inside:avoid }
  article,article p,aside small,.eyebrow { background:white; color:black }
  .ring { display:none }
  section { overflow:visible }
}
"""
