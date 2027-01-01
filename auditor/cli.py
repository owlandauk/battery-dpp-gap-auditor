import argparse
from datetime import date
from pathlib import Path

from .audit import audit
from .report import render
from .requests_csv import checklist


def main():
    parser = argparse.ArgumentParser(description="Review one EV model's supplier evidence")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--llm", action="store_true", help="Send unmatched lines to Anthropic")
    parser.add_argument("--ocr", action="store_true", help="Run local Tesseract on image-only pages")
    parser.add_argument("--decimal-comma", action="store_true", help="Accept decimal commas, no grouping separators")
    args = parser.parse_args()
    if not args.folder.is_dir() or args.folder.resolve() == args.out.resolve():
        parser.error("Choose an existing input folder and a different output directory")
    try:
        report = audit(args.folder, args.out, args.as_of, args.llm,
                       ocr=args.ocr, decimal_comma=args.decimal_comma)
    except ValueError as error:
        parser.error(str(error))
    path = args.out / "report.html"
    path.write_text(render(report), encoding="utf8")
    (args.out / "requests.csv").write_bytes(checklist(report).encode("utf-8-sig"))
    print(path.resolve())


if __name__ == "__main__":
    main()
