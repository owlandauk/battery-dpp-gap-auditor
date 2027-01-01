import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from auditor.audit import START, audit, normalize, timing
from auditor.ingest import Selection, extract
from auditor.report import render


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.out = self.folder / "result"

    def test_demo(self):
        result = audit(Path("examples/NC-72"), self.out, START)
        fields = result["fields"]
        self.assertEqual(len(fields), 30)
        self.assertFalse(result["conforms"])
        self.assertEqual(fields["energy"]["status"], "Present")
        self.assertEqual(len(fields["energy"]["evidence"]), 2)
        self.assertEqual(fields["efficiency"]["status"], "Invalid")
        self.assertEqual(fields["nomVoltage"]["status"], "Conflict")
        self.assertEqual(fields["chemistry"]["status"], "Conflict")
        self.assertEqual(fields["recycledLi"]["status"], "Future")
        self.assertEqual(fields["waste"]["status"], "Missing")
        self.assertIn("QC!A2:C2", render(result))
        self.assertIn("p.2 line", render(result))
        self.assertIn("Supplier.csv · row 1", render(result))
        draft = json.loads((self.out / "draft.jsonld").read_text())
        self.assertEqual(draft["energy"]["@value"], "72000")
        self.assertNotIn("efficiency", draft)
        self.assertNotIn("nomVoltage", draft)
        self.assertIn("nomVoltage", result["draft_issues"])

    def test_quantities(self):
        self.assertEqual(normalize("45 mOhm", "mΩ"), "45")
        self.assertEqual(normalize("0.045 Ω", "mΩ"), "45")
        self.assertIsNone(normalize("72 kWh", "Ah"))
        self.assertIsNone(normalize("12", "kg"))

    def test_dates(self):
        self.assertEqual(timing("mass", date(2027, 2, 17)), "Future")
        self.assertEqual(timing("mass", START), "Required")
        self.assertEqual(timing("recycledLi", date(2028, 8, 18)), "Review")

    def test_invalid_and_escape(self):
        (self.folder / "a.csv").write_text("Model,<script>bad()</script>\nWeight,2 kWh\nManufactured,2027-13\n")
        result = audit(self.folder, self.out, START)
        self.assertNotIn("<script>bad()", render(result))
        self.assertEqual(result["fields"]["mass"]["status"], "Invalid")
        self.assertEqual(result["fields"]["manufactured"]["status"], "Invalid")

    def test_before_start(self):
        result = audit(self.folder, self.out, date(2027, 2, 17))
        self.assertTrue(result["conforms"])
        self.assertEqual(result["fields"]["mass"]["status"], "Future")

    @patch("auditor.ingest.llm")
    def test_grounding(self, mock):
        (self.folder / "a.csv").write_text("This pack weighs 465 kg\n")
        mock.return_value = [Selection(index=0, field="mass", quote="465 kg"),
                             Selection(index=0, field="power", quote="465 W")]
        facts, notes = extract(self.folder, True)
        self.assertEqual([f.field for f in facts], ["mass"])
        self.assertIn("rejected", notes[0])

    @patch("auditor.ingest.llm", side_effect=ValueError)
    def test_fallback(self, mock):
        (self.folder / "a.csv").write_text("The pack weighs 465 kg\nModel,TBD\n")
        result = audit(self.folder, self.out, START, True)
        self.assertIn("fallback", result["extraction"])
        self.assertEqual(result["fields"]["model"]["status"], "Invalid")

    def test_complete_profile(self):
        from auditor.ingest import PROFILE
        values = {"manufactured": "2027-01", "category": "EV"}
        lines = [f"{k},{values.get(k, '1 '+v['unit'] if v['unit'] else 'example')}"
                 for k, v in PROFILE.items() if timing(k, START) == "Required"]
        (self.folder / "a.csv").write_text("\n".join(lines))
        self.assertTrue(audit(self.folder, self.out, START)["conforms"])
