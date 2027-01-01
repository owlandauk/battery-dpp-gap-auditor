"""Local document readers. Preserve page, cell and row coordinates."""
import csv
import re
import subprocess

import pymupdf
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def pdf_lines(path, ocr, warnings):
    with pymupdf.open(path) as doc:
        for page in doc:
            loc = f"p.{page.number+1}"
            text = page.get_text()
            if not text.strip():
                if not ocr:
                    warnings.append(f"{path.name} · {loc} · no text layer, try --ocr")
                    continue
                try:
                    pix = page.get_pixmap(dpi=240, colorspace=pymupdf.csGRAY)
                    result = subprocess.run(
                        ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
                        input=pix.tobytes("png"), capture_output=True, timeout=60, check=True)
                    text = result.stdout.decode("utf8")
                    loc += " OCR"
                    warnings.append(f"{path.name} · {loc} · verify recognized text against scan")
                except (OSError, subprocess.SubprocessError) as error:
                    warnings.append(f"{path.name} · {loc} · OCR failed ({type(error).__name__})")
                    continue
            for i, line in enumerate(text.splitlines(), 1):
                yield f"{loc} line {i}", line.strip()


def table_rows(records, sheet, aliases, clean, warnings, filename):
    headers = {}
    for i, row in enumerate(records, 1):
        cells = {get_column_letter(j): str(v).strip() for j, v in enumerate(row, 1)
                 if v is not None and str(v).strip()}
        if not cells:
            continue
        base = f"{sheet}!" if sheet else ""
        loc = f"{base}{next(iter(cells))}{i}:{next(reversed(cells))}{i}" if sheet else f"row {i}"
        labels = {}
        for col, value in cells.items():
            match = re.fullmatch(r"(.+?)\s*(?:\[([^]]+)\]|\(([^)]+)\))?", value)
            if match and clean(match[1]) in aliases:
                labels[col] = (match[1], match[2] or match[3] or "")
        if len(labels) >= 2:
            headers = labels
            continue
        if not headers:
            yield loc, " | ".join(cells.values())
            continue
        for col, value in cells.items():
            cell = f"{base}{col}{i}" if sheet else f"row {i} · {col}{i}"
            if col not in headers:
                warnings.append(f"{filename} · {cell} · unmapped column")
                continue
            label, unit = headers[col]
            if unit and re.fullmatch(r"[+-]?[0-9.,]+", value):
                value += " | " + unit
            yield cell, label + " | " + value


def rows(path, aliases, clean, warnings, ocr):
    if path.suffix.lower() == ".pdf":
        yield from pdf_lines(path, ocr, warnings)
    elif path.suffix.lower() == ".xlsx":
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            for sheet in book:
                yield from table_rows(sheet.values, sheet.title, aliases, clean, warnings, path.name)
        finally:
            book.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            sample = f.read(4096)
            f.seek(0)
            try:
                delimiter = csv.Sniffer().sniff(sample, delimiters=";,\t").delimiter
            except csv.Error:
                delimiter = ";" if ";" in sample else ","
            yield from table_rows(csv.reader(f, delimiter=delimiter), None, aliases,
                                  clean, warnings, path.name)
