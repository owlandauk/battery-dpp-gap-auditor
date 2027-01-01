import json
import re
from datetime import date
from decimal import Decimal

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, SH, XSD

from .ingest import PROFILE, extract

NS = Namespace("https://example.org/battery-audit/v1/")
START = date(2027, 2, 18)
EARLIEST = date(2028, 8, 18)
FACTORS = {"kg": {"g": "0.001"}, "Wh": {"kWh": "1000"}, "W": {"kW": "1000"},
           "V": {"mV": "0.001"}, "Ah": {"mAh": "0.001"}, "mΩ": {"Ω": "1000", "mOhm": "1", "Ohm": "1000"},
           "months": {"years": "12"}}


def timing(key, day):
    if key == "energy":
        return "Optional"
    if key == "recycledLi":
        return "Future" if day < EARLIEST else "Review"
    return "Required" if day >= START else "Future"


def normalize(raw, unit, decimal_comma=False):
    value = " ".join(raw.replace("|", " ").split())
    if value.casefold() in {"", "-", "n/a", "tbc", "tbd", "unknown", "null"}:
        return None
    if not unit:
        return value
    if decimal_comma:
        value = value.replace(",", ".")
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*([^\s]*)", value)
    if not m:
        return None
    scale = {unit: "1", **FACTORS.get(unit, {})}.get(m[2])
    if not scale:
        return None
    number = Decimal(m[1]) * Decimal(scale)
    return format(number.normalize(), "f") if number else "0"


def shapes(day):
    graph = Graph()
    graph.add((NS.Profile, RDF.type, SH.NodeShape))
    graph.add((NS.Profile, SH.targetClass, NS.EVBattery))
    for key, spec in PROFILE.items():
        prop, unit = NS["shape-" + key], spec["unit"]
        graph.add((NS.Profile, SH.property, prop))
        graph.add((prop, SH.path, NS[key]))
        graph.add((prop, SH.maxCount, Literal(1)))
        if timing(key, day) == "Required":
            graph.add((prop, SH.minCount, Literal(1)))
        graph.add((prop, SH.datatype, XSD.decimal if unit else XSD.string))
        if unit:
            bound = SH.minInclusive if unit in ("%", "mΩ", "months") else SH.minExclusive
            graph.add((prop, bound, Literal(0)))
            if unit == "%":
                graph.add((prop, SH.maxInclusive, Literal(100)))
            if unit in ("cycles", "months"):
                graph.add((prop, SH.pattern, Literal(r"^[0-9]+([.]0+)?$")))
        else:
            graph.add((prop, SH.minLength, Literal(1)))
        if key == "manufactured":
            graph.add((prop, SH.pattern, Literal(r"^[0-9]{4}-(0[1-9]|1[0-2])$")))
        if key == "category":
            graph.add((prop, SH.pattern, Literal("^(EV|electric vehicle battery)$")))
    return graph


def check(graph, rules):
    ok, result, _ = validate(graph, shacl_graph=rules)
    failures = {}
    for node in result.subjects(RDF.type, SH.ValidationResult):
        key = str(result.value(node, SH.resultPath)).removeprefix(str(NS))
        failures.setdefault(key, []).append(str(result.value(node, SH.resultMessage)))
    return ok, failures, result


def audit(folder, out, day, use_llm=False, *, ocr=False, decimal_comma=False):
    claims, warnings = extract(folder, use_llm, ocr)
    rules = shapes(day)
    candidates = Graph()
    candidates.add((NS.draft, RDF.type, NS.EVBattery))
    fields = {k: dict(s, timing=timing(k, day), evidence=[]) for k, s in PROFILE.items()}
    for claim in claims:
        spec = fields[claim.field]
        value = normalize(claim.raw, spec["unit"], decimal_comma)
        spec["evidence"].append(dict(raw=claim.raw, source=claim.source, normalized=value))
        # Unconvertible quantities stay strings so SHACL rejects the datatype.
        term = Literal(claim.raw if value is None else value,
                       datatype=XSD.decimal if value is not None and spec["unit"] else XSD.string)
        if value is None and not spec["unit"]:
            term = Literal("", datatype=XSD.string)
        candidates.add((NS.draft, NS[claim.field], term))
    _, problems, _ = check(candidates, rules)
    draft = {"@context": {"@vocab": str(NS)}, "@id": str(NS.draft), "@type": "EVBattery"}
    for key, spec in fields.items():
        values = {e["normalized"] for e in spec["evidence"]} - {None}
        if len(values) > 1:
            status = "Conflict"
        elif not spec["evidence"]:
            status = "Missing" if spec["timing"] == "Required" else spec["timing"]
        elif key in problems:
            status = "Invalid"
        else:
            status = "Present"
            draft[key] = {"@value": values.pop(), "@type": str(XSD.decimal if spec["unit"] else XSD.string)}
        spec.update(status=status, issues=sorted(problems.get(key, [])))
    if fields["model"]["status"] == "Conflict":
        raise ValueError("Multiple model identifiers found. Split the input into one folder per model.")
    draft["canonicalUnits"] = {k: v["unit"] for k, v in fields.items()
                               if k in draft and v["unit"]}
    data = Graph().parse(data=json.dumps(draft), format="json-ld")
    ok, errors, result = check(data, rules)
    report = dict(as_of=str(day), ocr=ocr, decimal_comma=decimal_comma, conforms=ok, fields=fields, warnings=warnings,
                  draft_issues=errors, extraction=("hybrid with offline fallback" if any(w.startswith("LLM unavailable") for w in warnings) else "hybrid") if use_llm else "offline")
    out.mkdir(exist_ok=True, parents=True)
    for name, obj in [("draft.jsonld", draft), ("report.json", report)]:
        (out / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")
    rules.serialize(out / "profile.ttl", format="turtle")
    result.serialize(out / "validation.ttl", format="turtle")
    return report
