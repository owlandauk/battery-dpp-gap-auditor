"""Versioned project interpretation of the original EU battery regulation."""
from datetime import date

VERSION = "ev-screening-0.3"
LAW = "https://eur-lex.europa.eu/eli/reg/2023/1542/oj/eng"
START = date(2027, 2, 18)
EARLIEST = date(2028, 8, 18)


def timing(key, day):
    if key == "energy":
        return "Optional"
    if key == "recycledLi":
        return "Future" if day < EARLIEST else "Review"
    return "Required" if day >= START else "Future"


def requirement(spec, day):
    key = spec["key"]
    entry = dict(profile=VERSION, scope="EV", timing=timing(key, day),
                 datatype="decimal" if spec["unit"] else "string",
                 mapping="local", source=None, provisions=[], earliest=None)
    if key == "energy":
        return dict(entry, condition="Supplementary energy check outside the required set.")
    provisions = ["Article 77(1)"]
    if spec["reference"].startswith("VI "):
        provisions.append("Annex XIII 1(a)")
    provisions.append("Annex " + spec["reference"])
    entry.update(source=LAW, provisions=provisions, earliest=START.isoformat(),
                 condition="EV passport screening assumption. Verify product-specific applicability.")
    if key == "recycledLi":
        entry.update(earliest=EARLIEST.isoformat(), condition=(
            "Check lithium in active materials and the later of 2028-08-18 or 24 months "
            "after entry into force of the relevant delegated act. Manual review required."))
    return entry
