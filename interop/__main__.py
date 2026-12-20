"""Offline command line interface, run from the repository root."""

import argparse
from dataclasses import asdict
from hashlib import file_digest
import json
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError

from .adapters.uslm import iter_sections
from .core import load_units, scan
from .profiles import claims, legislation
from .report import markdown


PROFILES = {"legislation": legislation.PROFILE, "claims": claims.PROFILE}


def read_uslm(path: Path, source: str, edition: str) -> list[dict]:
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    rows = []
    for section in iter_sections(path):
        locator = section["locator"]
        rows.append({
            "id": f"{locator}@{digest}",
            "pinpoint": f"{locator} {section['heading']}".strip(),
            "locator": locator,
            "kind": "synthetic" if source.startswith("urn:example:") else "uslm_section",
            "language": "en",
            "text": section["text"],
            "source": source,
            "edition": edition,
        })
    return [asdict(unit) for unit in load_units(rows)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    reader = commands.add_parser("uslm", help="Convert trusted House XML into JSON units")
    reader.add_argument("path", type=Path)
    reader.add_argument("--source", required=True, help="HTTPS source or synthetic urn:example:…")
    reader.add_argument("--edition", required=True, help="Release point including any omissions")
    scanner = commands.add_parser("scan", help="Tag a local JSON array and link USC citations")
    scanner.add_argument("path", type=Path)
    scanner.add_argument("--profile", choices=PROFILES, default="legislation")
    scanner.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    args = parser.parse_args()
    try:
        if args.command == "uslm":
            output = read_uslm(args.path, args.source, args.edition)
        else:
            units = load_units(json.loads(args.path.read_bytes()))
            output = scan(units, PROFILES[args.profile])
            if not args.json:
                sys.stdout.write(markdown(output))
                return
        print(json.dumps(output, indent=2, ensure_ascii=False))
    except (OSError, ValueError, ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    main()
