from collections import Counter
import csv
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from rdflib import Graph
from rdflib.namespace import DCTERMS, PROV, RDF

from auditor.api import create_app
from auditor.audit import START, audit
from auditor.evidence import E, impact
from auditor.regulations import LAW


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.report = audit(Path("examples/NC-72"), cls.folder, START)
        cls.graph = Graph().parse(cls.folder / "evidence.ttl")
        cls.client = TestClient(create_app(cls.folder), base_url="http://127.0.0.1")

    def test_traceability(self):
        claims = list(self.graph.subjects(RDF.type, E.Claim))
        counts = Counter()
        for claim in claims:
            doc = self.graph.value(claim, PROV.wasDerivedFrom)
            counts[str(self.graph.value(doc, DCTERMS.title))] += 1
            self.assertEqual(len(str(self.graph.value(doc, E.sha256))), 64)
            self.assertTrue(self.graph.value(claim, E.location))
        self.assertEqual(counts, {"Engineering.pdf": 17, "Lab.xlsx": 6, "Supplier.csv": 5})
        self.assertEqual(len(list(self.graph.subjects(RDF.type, E.Finding))), 30)

    def test_conflicts_remain_unaccepted(self):
        for node in self.graph.subjects(RDF.type, E.Finding):
            if str(self.graph.value(node, E.status)) == "Conflict":
                self.assertEqual(len(list(self.graph.objects(node, E.hasClaim))), 2)
                self.assertFalse(list(self.graph.objects(node, E.acceptedEvidence)))

    def test_impact(self):
        result = impact(self.graph, "Engineering.pdf")
        self.assertEqual(result["needs_review"], ["chemistry", "nomVoltage"])
        self.assertEqual(result["still_supported"], ["capacity", "energy", "mass", "warranty"])
        self.assertEqual(len(result["loses_support"]), 11)

    def test_duplicate_content(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ["supplier.csv", "copy.csv"]:
                (root / name).write_text("Weight,50 kg\n")
            audit(root, root / "out", START)
            graph = Graph().parse(root / "out/evidence.ttl")
            self.assertEqual(impact(graph, "copy.csv")["loses_support"], ["mass"])

    def test_rules(self):
        fields = self.report["fields"]
        self.assertEqual(fields["manufacturer"]["requirement"]["source"], LAW)
        self.assertIn("Annex XIII 1(a)", fields["plant"]["requirement"]["provisions"])
        self.assertEqual(fields["recycledLi"]["requirement"]["earliest"], "2028-08-18")
        self.assertIsNone(fields["energy"]["requirement"]["source"])

    def test_api(self):
        get = self.client.get
        self.assertIn("Document impact", get("/").text)
        self.assertEqual(get("/api/audit").json(), self.report)
        self.assertEqual(get("/api/fields/nomVoltage").json()["status"], "Conflict")
        self.assertEqual(get("/api/fields/bogus").status_code, 404)
        self.assertEqual(get("/api/impact", params={"document": "Engineering.pdf"}).json(),
                         impact(self.graph, "Engineering.pdf"))
        self.assertEqual(get("/api/impact?document=unknown").status_code, 404)
        self.assertEqual(get("/", headers={"host": "unknown.example"}).status_code, 400)
        self.assertEqual(len(Graph().parse(data=get("/api/evidence.ttl").text, format="ttl")),
                         len(self.graph))
        self.assertEqual(len(list(csv.reader(io.StringIO(get("/api/requests.csv").text)))), 11)
