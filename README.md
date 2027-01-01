# Battery DPP Gap Auditor

Which supplier claims can go into an EV battery passport draft, and which ones need another email to the supplier?

The bundled synthetic pack shows the difference. Engineering reports **72 kWh** and the supplier reports **72,000 Wh**. Both support the same value. Engineering also reports **360 V** while the lab reports **355 V**. The report keeps both citations and withholds nominal voltage from the JSON-LD draft.

## Try it offline

Install [uv](https://docs.astral.sh/uv/) and run from the repository root.

```sh
uv sync --locked --python 3.12
uv run battery-audit examples/NC-72 --as-of 2027-02-18
uv run python -m unittest discover -s tests -v
```

Open `out/report.html` in a browser. Select a count to filter the evidence table. The synthetic example has **19 present, 7 missing, 2 conflicting, 1 invalid and 1 future** field. The initial efficiency of 105% fails the percentage check. The draft fails SHACL by design.

| File in out/ | Contents |
| --- | --- |
| report.html | Standalone internal review with file and page, row or cell range |
| report.json | Original claims, normalized values, findings, extraction notes and draft errors |
| draft.jsonld | Accepted values and their canonical units in a local vocabulary |
| profile.ttl | SHACL shapes generated for the audit date |
| validation.ttl | SHACL validation of the serialized draft |

## Review your own documents

Place files for **one EV battery model** in a dedicated directory and run `uv run battery-audit supplier-data --out out/review`. The date defaults to today. Use `--as-of 2027-02-18` to simulate the passport start date. Output files are replaced on rerun. Keep supplier files and reports private.

- Text PDFs use one label and value per line, such as `Rated capacity: 200 Ah`. Scans require external OCR.
- XLSX and UTF-8 CSV support vertical label, value and optional unit columns. Formulas use cached results. Use decimal points and explicit units. See the [examples](examples/NC-72) and [field dictionary](auditor/profile.csv).
- The offline parser matches known labels. A quantity must use a supported unit of the correct dimension. Energy cannot substitute for charge capacity. Text comparisons are conservative and use exact normalized strings.
- With `--llm`, unmatched lines are sent to the configured Anthropic endpoint. Only enable this for approved data. Set `ANTHROPIC_MODEL` and `ANTHROPIC_API_KEY` or configure the SDK for your gateway. Model claims require a known key and a verbatim quote from the selected line. Check mappings manually. If the endpoint fails, review extraction notes for skipped lines.
- Python converts units before SHACL checks datatypes, counts and selected ranges. The auditor validates all candidates, removes disputed or invalid fields, then validates the draft again. A successful CLI exit means the report was generated. Inspect `conforms` and individual findings separately.

## Scope and legal references

This experimental 30-field screening profile draws on the [original EU Regulation 2023/1542](https://eur-lex.europa.eu/eli/reg/2023/1542/oj), Article 77, Annex XIII section 1 and Annex VI part A. The local example.org terms and validation choices have no official status. Rated energy is supplemental. The profile omits topics including carbon footprint, sourcing and restricted-access data. It does not certify compliance, check the truth of claims or validate the contents of referenced documents.

For planning, the profile marks 28 selected fields required from 18 February 2027. Earlier audits can pass SHACL with no data. Recycled lithium is a conditional example. Under Article 8(1), the later of 18 August 2028 and 24 months after the relevant delegated act enters into force applies, subject to composition and scope. The tool flags manual review from the earliest date. Check current consolidated law, delegated acts and product applicability before operational use.
