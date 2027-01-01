# Battery DPP Gap Auditor

Which supplier claims can go into an EV battery passport draft, and which ones need another email to the supplier?

The bundled synthetic pack shows the difference. Engineering reports **72 kWh** and the supplier reports **72,000 Wh**. Both support the same value. Engineering also reports **360 V** while the lab reports **355 V**. The report keeps both citations and withholds nominal voltage from the JSON-LD draft.

![NC-72 evidence review with two conflicting specifications](docs/report.png)

The demo has accepted evidence for **18 of 28 required fields**. Download the ten outstanding requests as a supplier checklist. The checklist leaves out internal filenames, extracted values and other suppliers' claims.

## Try it offline

Install [uv](https://docs.astral.sh/uv/) and run from the repository root.

```sh
uv sync --locked --python 3.12
uv run battery-audit examples/NC-72 --as-of 2027-02-18
uv run python -m unittest discover -s tests -v
```

Open `out/report.html` in a browser. Select a count and search by field, filename or value to filter the evidence table. The synthetic example has **19 present, 7 missing, 2 conflicting, 1 invalid and 1 future** field. The initial efficiency of 105% fails the percentage check. The draft fails SHACL by design.

| File in out/ | Contents |
| --- | --- |
| report.html | Standalone internal review with file and page, row or cell range |
| requests.csv | Required gaps with blank response and evidence columns |
| report.json | Original claims, normalized values, findings, extraction notes and draft errors |
| evidence.ttl | PROV-O evidence graph including disputed and invalid claims |
| draft.jsonld | Accepted values and their canonical units in a local vocabulary |
| profile.ttl | SHACL shapes generated for the audit date |
| validation.ttl | SHACL validation of the serialized draft |

## What happens if a document is withdrawn?

Open **Document impact** and expand **Engineering.pdf**. Eleven fields would lose their only support, four retain other evidence and two need review. The preview uses a SPARQL query on the evidence graph. Byte-identical copies count as one source. A different file hash alone cannot establish that two suppliers are independent.

Each finding links to candidate claims, including rejected values. Claims carry the extraction method, raw text, normalized value when available, source location and a link to a document with its SHA-256 digest. The local profile records dates, conditions and references. Review the [project scope](PROJECT.md) and [remaining work](PROGRESS.md).

### Read-only local API

After generating a fresh v0.3 audit, run the following command and open [the local report](http://127.0.0.1:8765/).

```sh
uv run battery-review out
```

The server reads a trusted local snapshot on startup. Restart it to load another revision. It binds to loopback and has no authentication. Keep it private.

| GET | Result |
| --- | --- |
| /api/audit | Complete internal report |
| /api/fields/nomVoltage | Field requirements, claims and validation issues |
| /api/impact?document=Engineering.pdf | Fields affected by withdrawing the file and identical copies |
| /api/evidence.ttl | RDF graph |
| /api/requests.csv | Supplier checklist |

## Try a scan and a German spreadsheet

The synthetic [DE-48 pack](examples/DE-48) pairs a semicolon-delimited horizontal table with an image-only PDF. Install Tesseract with English language data for this example (`brew install tesseract` on macOS or `sudo apt install tesseract-ocr` on Ubuntu).

```sh
uv run battery-audit examples/DE-48 --as-of 2027-02-18 --ocr --decimal-comma --out out/de
```

Look for **400 V** in both CSV cell C2 and the scanned first page. The energy header supplies kWh, so 48,5 becomes 48,500 Wh. The OCR path runs locally on pages with no text layer. It uses English recognition and expects label-value lines. Check OCR values manually, especially decimal points and units. If OCR fails, the report lists a warning. Combining OCR with `--llm` can send unmatched recognized lines to the model endpoint.

## How evidence becomes a draft

```mermaid
flowchart LR
    A[PDF / XLSX / CSV] --> B[Local readers and optional OCR]
    B --> C[Field mapping]
    C -->|Unmatched lines only| D[Optional LLM]
    D -->|Verified quotes| E[Unit conversion]
    C --> E
    E --> F[SHACL checks on candidates]
    F --> G[Evidence report and checklist]
    F --> H[Accepted JSON-LD values]
    H --> I[Draft SHACL validation]
```

## Review your own documents

Place files for **one EV battery model** in a dedicated directory and run `uv run battery-audit supplier-data --out out/review`. The date defaults to today. Use `--as-of 2027-02-18` to simulate the passport start date. Output files are replaced on rerun. Keep supplier files and reports private.

- Text PDFs use one label and value per line, such as `Rated capacity: 200 Ah`. Enable `--ocr` for image-only pages.
- XLSX and UTF-8 CSV support vertical label, value and optional unit columns. Formulas use cached results. Horizontal tables need at least two recognized headers in one row. Put units in the header, e.g. `Nennspannung [V]`, or in the cell. The reader supports a limited set of German aliases. Use decimal points by default, or enable `--decimal-comma` for decimal commas. Avoid thousands separators. If multiple distinct model IDs are extracted, the audit stops before writing outputs. A failed run leaves any existing output unchanged. See the [examples](examples/NC-72) and [field dictionary](auditor/profile.csv).
- The offline parser matches known labels. A quantity must use a supported unit of the correct dimension. Energy cannot substitute for charge capacity. Text comparisons are conservative and use exact normalized strings.
- With `--llm`, unmatched lines are sent to the configured Anthropic endpoint. Only enable this for approved data. Set `ANTHROPIC_MODEL` and `ANTHROPIC_API_KEY` or configure the SDK for your gateway. Model claims require a known key and a verbatim quote from the selected line. Check mappings manually. If the endpoint fails, review extraction notes for skipped lines.
- Python converts units before SHACL checks datatypes, counts and selected ranges. The auditor validates all candidates, removes disputed or invalid fields, then validates the draft again. A successful CLI exit means the report was generated. Inspect `conforms` and individual findings separately.

## Scope and legal references

This experimental 30-field screening profile draws on the [original EU Regulation 2023/1542](https://eur-lex.europa.eu/eli/reg/2023/1542/oj), Article 77, Annex XIII section 1 and Annex VI part A. The local example.org terms and validation choices have no official status. Rated energy is supplemental. The profile omits topics including carbon footprint, sourcing and restricted-access data. It does not certify compliance, check the truth of claims or validate the contents of referenced documents.

For planning, the profile marks 28 selected fields required from 18 February 2027. Earlier audits can pass SHACL with no data. Recycled lithium is a conditional example. Under Article 8(1), the later of 18 August 2028 and 24 months after the relevant delegated act enters into force applies, subject to composition and scope. The tool flags manual review from the earliest date. Check current consolidated law, delegated acts and product applicability before operational use.
