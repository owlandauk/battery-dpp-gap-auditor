import csv
import pymupdf
from openpyxl import Workbook


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError("Choose an empty demo directory")
    with pymupdf.open() as doc:
        for lines in [
            ["Manufacturer: Northcell Demo GmbH", "Model: NC-72", "Category: EV",
             "Factory: Ulm, DE", "Production month: 2027-01", "Chemistry: NMC",
             "Mass: 465 kg", "Rated energy: 72 kWh", "Rated capacity: 200 Ah"],
            ["Min voltage: 290 V", "Nominal voltage: 360 V", "Max voltage: 420 V",
             "Original power: 150 kW", "Cycle life: 1800 cycles", "Warranty: 8 years",
             "Cycle test C-rate: 1 C", "Pack resistance: 45 mOhm"]]:
            page = doc.new_page()
            page.insert_text((52, 65), "NC-72   /   SYNTHETIC ENGINEERING SHEET", fontsize=17)
            page.insert_text((52, 120), "\n".join(lines), fontsize=13, lineheight=1.8)
        doc.save(folder / "Engineering.pdf")
    book = Workbook()
    sheet = book.active
    sheet.title = "QC"
    for row in [["Weight", 465000, "g"], ["Rated voltage", 355, "V"],
                ["Rated capacity", 200000, "mAh"], ["Initial round trip efficiency", 105, "%"],
                ["Cell resistance", 1.8, "mΩ"], ["Exhaustion threshold", 70, "%"]]:
        sheet.append(row)
    book.save(folder / "Lab.xlsx")
    with (folder / "Supplier.csv").open("w", newline="", encoding="utf8") as f:
        csv.writer(f).writerows([["Energy", "72000 Wh"], ["Cell chemistry", "LFP"],
                                 ["Fire suppressant", "See safety sheet section 5"],
                                 ["Renewable content", "4 %"], ["Warranty", "96 months"]])
