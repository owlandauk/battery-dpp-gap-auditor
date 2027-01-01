from collections import Counter
from html import escape as esc

ORDER = ["Conflict", "Invalid", "Missing", "Review", "Future", "Present", "Optional"]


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
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Passport gap report</title><style>
*{{box-sizing:border-box}}body{{background:#f4f6f5;color:#142f32;font:15px/1.5 system-ui;margin:0}}
main{{max-width:1120px;margin:auto;padding:4vw}}header{{border-top:5px solid #097260;padding-top:22px}}
h1{{font-size:clamp(25px,4vw,40px);letter-spacing:-.04em;margin:8px 0}}
small,footer{{display:block;color:#54666a;font-size:13px;margin-top:5px}}nav{{display:flex;flex-wrap:wrap;gap:8px;margin:26px 0}}
button,span{{background:white;color:#274449;border:none;border-radius:6px;padding:4px 10px;font-weight:650}}
button{{flex:1;padding:13px;text-align:left}}b{{display:block;font-size:26px}}
button,summary{{cursor:pointer}}button[aria-pressed=true]{{outline:2px solid #23494e}}
.Conflict,.Invalid{{background:#ffe5df;color:#962e18}}.Missing{{background:#ffefc9;color:#794300}}
.Present{{background:#d7f3e7;color:#125744}}.Future,.Review{{background:#e2ebff;color:#25498e}}
section{{overflow:auto}}table{{width:100%;border-collapse:collapse;background:white;text-align:left}}
td,th{{padding:16px;border-bottom:1px solid #dee5e4;vertical-align:top;overflow-wrap:anywhere}}
td:first-child{{width:31%}}td:nth-child(2){{width:28%}}th{{background:#193e41;color:white}}
div+div{{border-top:1px dashed #d2dddd;margin-top:9px;padding-top:9px}}details,footer{{margin-top:16px}}
@media print{{tr[hidden]{{display:table-row}}tr{{break-inside:avoid}}}}
</style><main><header>BATTERY PASSPORT &nbsp; / &nbsp; EV MODEL &nbsp; · &nbsp; {report['as_of']}
<h1>{title} · Evidence review</h1>
Draft SHACL check <strong>{'passed' if report['conforms'] else 'failed'}</strong>
 · {report['extraction']} extraction · Conflicting and invalid values are withheld from the draft.</header>
<nav><button data-filter="All" aria-pressed="true">All fields<b>{len(fields)}</b></button>{cards}</nav>
<section><table><thead><tr><th>Data point</th><th>Finding</th><th>Supplier evidence</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></section>
<details><summary>Extraction notes ({len(report['warnings'])})</summary><ul>{warnings}</ul></details>
<footer>Local screening profile based on <a href="https://eur-lex.europa.eu/eli/reg/2023/1542/oj">Regulation (EU) 2023/1542</a>,
Annexes VI and XIII. Passport start 18 Feb 2027. Article 8 depends on delegated legislation and composition.
Presence does not establish accuracy or legal compliance. Internal report contains supplier data.</footer></main>
<script>const buttons=document.querySelectorAll('button');
buttons.forEach(b=>b.onclick=()=>{{
buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
document.querySelectorAll('tbody tr').forEach(r=>r.hidden=b.dataset.filter!=='All'&&r.dataset.status!==b.dataset.filter)
}})</script></html>"""
