"""Build and query one immutable evidence snapshot per audit."""
import hashlib
import json

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV, RDF, RDFS, XSD

E = Namespace("https://example.org/battery-audit/evidence/")


def evidence_graph(report):
    graph = Graph()
    graph.bind("ev", E)
    graph.bind("prov", PROV)
    graph.bind("dct", DCTERMS)
    digest = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    base = Namespace(f"urn:battery-audit:{digest}:")
    run = base.run
    graph.add((run, RDF.type, PROV.Activity))
    graph.add((run, E.asOf, Literal(report["as_of"], datatype=XSD.date)))
    graph.add((run, E.profile, Literal(report["profile"])))
    for key, field in report["fields"].items():
        node = base["field:" + key]
        rule = field["requirement"]
        graph.add((node, RDF.type, E.Finding))
        graph.add((node, PROV.wasGeneratedBy, run))
        graph.add((node, RDFS.label, Literal(field["label"])))
        for prop, value in [(E.key, key), (E.status, field["status"]),
                            (E.timing, field["timing"]), (E.unit, field["unit"]),
                            (E.condition, rule["condition"])]:
            graph.add((node, prop, Literal(value)))
        if rule["source"]:
            graph.add((node, DCTERMS.source, URIRef(rule["source"])))
            graph.add((node, E.earliest, Literal(rule["earliest"], datatype=XSD.date)))
            for ref in rule["provisions"]:
                graph.add((node, E.provision, Literal(ref)))
        for i, ev in enumerate(field["evidence"]):
            claim = base[f"claim:{key}:{i}"]
            document = base["doc:" + hashlib.sha256(ev["document"].encode()).hexdigest()]
            graph.add((document, RDF.type, PROV.Entity))
            graph.add((document, DCTERMS.title, Literal(ev["document"])))
            graph.add((document, E.sha256, Literal(ev["sha256"])))
            graph.add((run, PROV.used, document))
            graph.add((claim, RDF.type, E.Claim))
            graph.add((claim, PROV.wasDerivedFrom, document))
            graph.add((claim, PROV.wasGeneratedBy, run))
            graph.add((claim, E.location, Literal(ev["location"])))
            graph.add((claim, E.method, Literal(ev["method"])))
            graph.add((claim, E.raw, Literal(ev["raw"])))
            if ev["normalized"] is not None:
                datatype = XSD.decimal if field["unit"] else XSD.string
                graph.add((claim, E.normalized, Literal(ev["normalized"], datatype=datatype)))
            graph.add((node, E.hasClaim, claim))
            if field["status"] == "Present":
                graph.add((node, E.acceptedEvidence, claim))
    return graph


def impact(graph, filename):
    """Count independent remaining file contents, even if a file was renamed."""
    rows = graph.query("""
        SELECT DISTINCT ?key ?status ?timing ?digest WHERE {
          ?doc dct:title ?filename ; ev:sha256 ?removed .
          ?finding ev:hasClaim/prov:wasDerivedFrom ?doc ;
                   ev:key ?key ; ev:status ?status ; ev:timing ?timing .
          OPTIONAL {
            ?finding ev:acceptedEvidence/prov:wasDerivedFrom/ev:sha256 ?digest .
            FILTER (?digest != ?removed)
          }
        } ORDER BY ?key
    """, initNs={"ev": E, "dct": DCTERMS, "prov": PROV},
        initBindings={"filename": Literal(filename)})
    result = {"loses_support": [], "still_supported": [], "needs_review": []}
    seen = set()
    for row in rows:
        key = str(row.key)
        if key in seen:
            continue
        seen.add(key)
        if str(row.status) != "Present":
            result["needs_review"].append(key)
        elif row.digest is None:
            result["loses_support"].append(key)
        else:
            result["still_supported"].append(key)
    if not seen:
        raise KeyError(filename)
    return result
