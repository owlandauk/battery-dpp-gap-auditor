import argparse
from datetime import date
from pathlib import Path

from .audit import audit
from .report import render


def main():
    parser = argparse.ArgumentParser(description="Review one EV model's supplier evidence")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--llm", action="store_true", help="Send unmatched lines to Anthropic")
    args = parser.parse_args()
    if not args.folder.is_dir() or args.folder.resolve() == args.out.resolve():
        parser.error("Choose an existing input folder and a different output directory")
    report = audit(args.folder, args.out, args.as_of, args.llm)
    path = args.out / "report.html"
    path.write_text(render(report), encoding="utf8")
    print(path.resolve())


if __name__ == "__main__":
    main()
