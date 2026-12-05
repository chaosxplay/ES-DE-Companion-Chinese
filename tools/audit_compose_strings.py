#!/usr/bin/env python3
"""Find likely hard-coded user-facing Compose strings in Kotlin source.

This is a review aid, not a Kotlin parser. Every match must be checked manually:
dynamic metadata, protocol values, file names and developer diagnostics are not
translation targets.
"""
from __future__ import annotations
import argparse
import csv
import re
from pathlib import Path

PATTERNS = [
    ("Text", re.compile(r'\bText\s*\(\s*(?:text\s*=\s*)?"((?:\\.|[^"\\])*)"')),
    ("contentDescription", re.compile(r'\bcontentDescription\s*=\s*"((?:\\.|[^"\\])*)"')),
    ("placeholder", re.compile(r'\bplaceholder\s*=\s*\{\s*Text\s*\(\s*"((?:\\.|[^"\\])*)"')),
    ("label", re.compile(r'\blabel\s*=\s*\{\s*Text\s*\(\s*"((?:\\.|[^"\\])*)"')),
    ("title", re.compile(r'\btitle\s*=\s*\{\s*Text\s*\(\s*"((?:\\.|[^"\\])*)"')),
    ("supportingText", re.compile(r'\bsupportingText\s*=\s*\{\s*Text\s*\(\s*"((?:\\.|[^"\\])*)"')),
]

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path, help="Kotlin source root to scan")
    parser.add_argument("--output", type=Path, default=Path("localization-audit.tsv"))
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"source directory does not exist: {root}")

    rows: list[tuple[str, int, str, str]] = []
    for source in sorted(root.rglob("*.kt")):
        try:
            content = source.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        for line_number, line in enumerate(content.splitlines(), 1):
            for api, pattern in PATTERNS:
                for match in pattern.finditer(line):
                    value = match.group(1)
                    if value.strip():
                        rows.append((source.relative_to(root).as_posix(), line_number, api, value))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("file", "line", "ui_api", "literal"))
        writer.writerows(rows)
    print(f"Scanned: {root}")
    print(f"Potential hard-coded UI strings: {len(rows)}")
    print(f"Report: {args.output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
