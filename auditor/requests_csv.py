"""Generate a supplier-facing checklist without exposing internal evidence."""
import csv
import io

ACTIONS = {
    "Missing": "Provide the specification and supporting document.",
    "Conflict": "Confirm the current value and applicable revision.",
    "Invalid": "Correct the value, unit or range and attach evidence.",
}


def checklist(report):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Data point", "Unit", "Reference", "Finding", "Request",
                     "Supplier response", "Evidence reference"])
    for spec in report["fields"].values():
        status = spec["status"]
        if status in ACTIONS and spec["timing"] == "Required":
            writer.writerow([spec["label"], spec["unit"], spec["reference"], status,
                             ACTIONS[status], "", ""])
    return output.getvalue()
