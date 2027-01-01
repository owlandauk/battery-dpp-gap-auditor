# Battery DPP Gap Auditor

Find missing, conflicting or invalid EV battery passport data in supplier PDFs, Excel files and CSVs, with citations back to the source.

![NC-72 report showing 19 present fields, 10 gaps and 1 future field, with conflicting voltage readings from a PDF and an Excel sheet](docs/report-screenshot.png)

## Try it offline

Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands in a terminal. The first setup downloads Python 3.12 if needed and installs the dependencies. The sample audit runs locally without an API key.

```sh
git clone https://github.com/owlandauk/battery-dpp-gap-auditor.git
cd battery-dpp-gap-auditor
uv sync --locked --python 3.12
uv run battery-audit examples/NC-72 --as-of 2027-02-18
```

**Open `out/report.html` in your browser.** The synthetic sample should show **19 present / 7 missing / 2 conflicting / 1 invalid / 1 future**. The draft fails SHACL by design.

Select **Conflict** to compare **360 V** in the PDF with **355 V** in the spreadsheet. The draft leaves out nominal voltage. In contrast, **72 kWh** and **72,000 Wh** agree after conversion.

The coverage ring counts only required fields. Of the 19 present fields, rated energy is supplemental, so **18 of 28 required fields** have accepted evidence. Download the ten outstanding requests as a CSV without internal filenames or supplier values.

## How it works

**LLMs extract, deterministic rules judge.** The offline parser matches known labels. An optional LLM can extract candidates from unmatched lines.

1. Parse documents, record page or cell references and normalize units.
2. Validate candidate values against SHACL shapes for the audit date.
3. Withhold conflicting and invalid values from the JSON-LD draft.
4. Validate the draft with SHACL, then write the gap report and supplier checklist.

## Use your own data

Create a folder named `supplier-data` for **one EV battery model**. Save this [CSV template](examples/template/battery.csv) as `supplier-data/battery.csv` and replace the sample values. The three columns are **label, value, unit**. Omit the header and leave the unit empty for text.

```csv
Manufacturer,Northcell Demo GmbH,
Model,NC-72,
Battery category,EV,
Chemistry,NMC,
Rated capacity,200,Ah
Nominal voltage,360,V
Rated energy,72,kWh
Weight,465,kg
```

```sh
uv run battery-audit supplier-data --as-of 2027-02-18 --out out/review
```

Open `out/review/report.html`. Omit `--as-of` to use today's date. Rerunning replaces files in the selected output folder. Keep supplier documents and internal reports private.

- **PDF** — Use one `Label: value` per line, such as `Rated capacity: 200 Ah`. Scans need OCR first. Run it separately or use [local Tesseract with `--ocr`](#try-a-scan-and-a-german-spreadsheet).
- **CSV and Excel** — Use UTF-8 CSV or XLSX with the [recognized labels](auditor/profile.csv). Horizontal sheets need at least two recognized headers in one row. Put units in the cell or header, e.g. `Weight [kg]`. Formulas use cached results. Use decimal points or enable `--decimal-comma`. Avoid thousands separators.
- **Optional LLM** — With `--llm`, unmatched lines go to the configured Anthropic endpoint. Only enable this for approved data. Set `ANTHROPIC_MODEL` and `ANTHROPIC_API_KEY` or configure the SDK for your gateway. Check mappings and extraction notes manually. A verbatim quote can still be assigned to the wrong field.

## Output files

A successful command means the report was written. Check `conforms` in `report.json` and review the findings before using the draft.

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

## Scope and legal references

This experimental 30-field screening profile draws on the [original EU Regulation 2023/1542](https://eur-lex.europa.eu/eli/reg/2023/1542/oj), Article 77, Annex XIII section 1 and Annex VI part A. The local example.org terms and validation choices have no official status. Rated energy is supplemental. The profile omits topics including carbon footprint, sourcing and restricted-access data. It does not certify compliance, check the truth of claims or validate the contents of referenced documents.

For planning, the profile marks 28 selected fields required from 18 February 2027. Earlier audits can pass SHACL with no data. Recycled lithium is a conditional example. Under Article 8(1), the later of 18 August 2028 and 24 months after the relevant delegated act enters into force applies, subject to composition and scope. The tool flags manual review from the earliest date. Check current consolidated law, delegated acts and product applicability before operational use.

## Tests

```sh
uv run python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE) applies to this project's code and documentation. Dependencies retain their own licenses.
