import csv
import io
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pymupdf
from openpyxl import Workbook

from auditor.audit import START, audit
from auditor.ingest import extract
from auditor.report import render
from auditor.requests_csv import checklist


def scan(target):
    with pymupdf.open() as original, pymupdf.open() as output:
        page = original.new_page(width=420, height=180)
        page.insert_text((25, 55), "Rated capacity: 120 Ah", fontsize=18)
        page.insert_text((25, 98), "Nominal voltage: 400 V", fontsize=18)
        image = page.get_pixmap(dpi=200).tobytes("png")
        copy = output.new_page(width=420, height=180)
        copy.insert_image(copy.rect, stream=image)
        output.save(target)


class Readers(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "output"

    def test_horizontal_csv(self):
        folder = Path("examples/DE-48")
        fields = audit(folder, self.out, START, decimal_comma=True)["fields"]
        self.assertEqual(fields["energy"]["evidence"][0]["normalized"], "48500")
        self.assertIn("row 2 · D2", fields["energy"]["evidence"][0]["source"])
        self.assertEqual(fields["manufacturer"]["status"], "Present")
        self.assertEqual(audit(folder, self.out, START)["fields"]["energy"]["status"], "Invalid")

    def test_excel_cells(self):
        book = Workbook()
        book.active.append(["Modell", "Nennkapazität (Ah)", "Weight [kg]"])
        book.active.append(["A1", 125, "200000 g"])
        book.save(self.root / "qc.xlsx")
        fields = audit(self.root, self.out, START)["fields"]
        self.assertEqual(fields["mass"]["evidence"][0]["normalized"], "200")
        self.assertIn("Sheet!B2", fields["capacity"]["evidence"][0]["source"])

    def test_mixed_models(self):
        (self.root / "a.csv").write_text("Model,Weight [kg]\nA,13\nB,18\n")
        with self.assertRaisesRegex(ValueError, "Multiple model"):
            audit(self.root, self.out, START)
        self.assertFalse(self.out.exists())

    def test_checklist(self):
        report = audit(Path("examples/NC-72"), self.out, START)
        content = checklist(report)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(content)))), 10)
        self.assertNotIn("Engineering.pdf", content)
        self.assertNotIn("360 V", content)
        self.assertNotIn("Recycled lithium", content)
        self.assertIn("18 of 28 required fields", render(report))

    @patch("auditor.readers.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_ocr(self, run):
        scan(self.root / "scan.pdf")
        self.assertIn("no text layer", extract(self.root)[1][0])
        run.assert_not_called()
        self.assertIn("OCR failed", extract(self.root, ocr=True)[1][0])

    @unittest.skipUnless(shutil.which("tesseract"), "Local Tesseract required")
    def test_real_ocr(self):
        scan(self.root / "scan.pdf")
        fields = audit(self.root, self.out, START, ocr=True)["fields"]
        self.assertEqual(fields["capacity"]["evidence"][0]["normalized"], "120")
        self.assertIn("p.1 OCR", fields["nomVoltage"]["evidence"][0]["source"])
