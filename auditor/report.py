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
            evidence.append(f'<div>{esc(e["raw"])}{value}<small>{esc(e["source"])}</small></div>')
        hint = {"Missing": "Request supplier evidence", "Conflict": "Reconcile sources",
                "Invalid": "Check type, unit or range", "Review": "Confirm applicability",
                "Future": "Plan collection", "Optional": "No action"}.get(status, "")
        if key == "recycledLi":
            hint += " · Earliest 18 Aug 2028, subject to Article 8(1)"
        if f["issues"] and evidence:
            hint += "<details><summary>SHACL</summary>" + esc(" ".join(f["issues"])) + "</details>"
        rows.append(f"""<tr data-status="{status}"><td><strong>{esc(f['label'])}</strong>
        <small>{esc(f['reference'])} · {f['timing']} {unit}</small></td>
        <td><span class="{status}">{status}</span><small>{hint}</small></td>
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
                f'↓ &nbsp; Supplier checklist ({total-ready})</a>' if total > ready else "")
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
*{box-sizing:border-box}body{background:#f3f5f4;color:#142f32;font:15px/1.5 system-ui;margin:0}
main{max-width:1180px;margin:auto;padding:0 4vw 45px}
header,article,aside,.tools,.brand{display:flex;align-items:center;gap:14px}
header,article{justify-content:space-between}header{padding:21px 0}
.brand{font-weight:650;gap:10px}em{color:#829792;font-weight:400}
i{border:2px solid #08795c;border-radius:4px;width:25px;height:15px;position:relative;
background:linear-gradient(90deg,#08795c 70%,transparent 70%);background-clip:content-box;padding:2px}
i:after{content:'';position:absolute;right:-5px;top:3px;height:5px;width:2px;background:#08795c}
article{background:#103c3c;color:white;border-radius:16px;padding:32px 38px;flex-wrap:wrap}
.eyebrow,header small{font:600 11px monospace;letter-spacing:.13em}
.eyebrow{color:#99ead0}h1{font-size:clamp(28px,4vw,46px);letter-spacing:-.04em;margin:4px 0;overflow-wrap:anywhere}
article p{margin:0;color:#d4e5e3}article a{display:inline-block;background:#adf2d2;color:#103c3c;
border-radius:8px;font-weight:650;padding:10px 16px;margin-top:22px;text-decoration:none}
aside{gap:20px}aside small{color:#b6cfcd}aside strong{font-size:18px}
.ring{display:grid;place-items:center;width:120px;aspect-ratio:1;border-radius:50%;
background:conic-gradient(#93ebc4 var(--pct),#305958 0)}
.ring b{display:grid;place-items:center;background:#103c3c;width:84%;aspect-ratio:1;border-radius:50%;font-size:28px}
small,footer,output{display:block;color:#54666a;font-size:13px;margin-top:5px}
nav{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0}
button,span{background:white;color:#274449;border:none;border-radius:6px;padding:4px 10px;font-weight:650}
button{flex:1;padding:13px 16px;text-align:left;min-width:100px;border-radius:10px}
button b{display:block;font-size:26px;margin-top:6px}button,summary{cursor:pointer}
button[aria-pressed=true]{outline:2px solid #23494e;outline-offset:1px}
.Conflict,.Invalid{background:#ffe5df;color:#962e18}.Missing{background:#ffefc9;color:#794300}
.Present{background:#d7f3e7;color:#125744}.Future,.Review{background:#e2ebff;color:#25498e}
.tools{flex-wrap:wrap;margin:28px 0 14px}h2{font-size:20px;margin:0 auto 0 0}
input{border:1px solid #c9d6d3;border-radius:8px;padding:11px;width:260px;max-width:100%;font-size:14px}
section{overflow:auto;border-radius:12px;background:white}table{width:100%;border-collapse:collapse;text-align:left}
td,th{padding:16px;border-bottom:1px solid #dee5e4;vertical-align:top;overflow-wrap:anywhere}
td:first-child{width:31%}td:nth-child(2){width:28%}th{background:#dfe9e6;font-size:13px}
td div+div{border-top:1px dashed #d2dddd;margin-top:9px;padding-top:9px}details,footer{margin-top:16px}
.impact{background:white;border-radius:10px;padding:14px 18px;overflow-wrap:anywhere}
.impact>summary{font-weight:650}.impact details{border-top:1px solid #dfe9e6;padding-top:10px}
#empty{padding:14px}footer a{color:#166553}
@media(max-width:720px){article{padding:22px}header{flex-wrap:wrap}.ring{width:88px}.ring b{font-size:21px}
aside{gap:10px}aside strong{font-size:15px}thead{display:none}tr:not([hidden]),td{display:block}
td:first-child,td:nth-child(2),td{width:100%;border:0;padding:9px 16px}tr{border-bottom:2px solid #dfe9e6}
h2{width:100%}input{flex:1;min-width:0}}
@media print{nav,.tools,article a,#empty{display:none}tr[hidden]{display:table-row}tr{break-inside:avoid}
article,article p,aside small{background:white;color:black}.ring{display:none}section{overflow:visible}}
"""
