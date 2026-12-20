"""Check an existing run against separately pinned GovInfo 2024 section bodies."""

import argparse
import html
import json
import re
from pathlib import Path

from interop.acquisition import acquire, cached, write_json
from interop.profiles.legislation import citations
from interop.reproduce import text_hash


def normalized(text):
    return "".join(text.translate(str.maketrans("“”’", "\"\"'")).split())


def annual_body(path, locator):
    page = path.read_text(encoding="utf-8")
    title, section = locator.split("/")[-2:]
    identity = f"documentid:{title[1:]}_{section[1:]} "
    if identity not in page or "United States Code, 2024 Edition" not in page:
        raise ValueError(f"Unexpected GovInfo identity for {locator}")
    _, start, rest = page.partition("<!-- field-start:statute -->")
    statute, end, _ = rest.partition("<!-- field-end:statute -->")
    if not start or not end or not statute.strip():
        raise ValueError("Missing statute field")
    body, markers = re.subn(r"<sup><a [^>]*>\d+</a></sup>", "", statute)
    return normalized(html.unescape(re.sub(r"<[^>]*>", "", body))), markers


def check(run, cache, specs):
    index, bodies = {}, {}
    with (run / "sections.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            key = row["locator"]
            index.setdefault(key, []).append(row["id"])
            if key in specs:
                if key in bodies:
                    raise ValueError("Compare one House release at a time")
                bodies[key] = normalized(row["text"])
    checks, overlay = [], dict(index)
    for key, spec in specs.items():
        path, receipt = cached(spec, cache)
        body, markers = annual_body(path, key)
        checks.append(dict(spec, acquisition=receipt, linked_markers_removed=markers,
                           annual_normalized_sha256=text_hash(body),
                           house_normalized_sha256=text_hash(bodies[key]),
                           equal=body == bodies[key]))
        overlay[key] = [*index[key], f"{key}@{spec['sha256']}"]

    controls = []
    evidence = json.loads((run / "evidence.json").read_bytes())
    if evidence["missing"]:
        raise ValueError(f"Missing evidence: {evidence['missing']}")
    for row in evidence["passages"]:
        if not any(h.get("target") in specs for h in row["citations"]):
            raise ValueError(f"No annual target for {row['locator']}")
        for hit in row["citations"]:
            if hit.get("target") not in specs:
                continue
            key = hit["target"]
            without = dict(index)
            del without[key]
            changes = {}
            for case, lookup in (("house", index), ("removed", without), ("both", overlay)):
                observed, = citations(hit["surface"], lookup)
                changes[case] = dict(status=observed["status"], candidates=observed["candidates"])
            controls.append(dict(locator=row["locator"], surface=hit["surface"], **changes))
    result = dict(publisher="U.S. Government Publishing Office, GovInfo", jurisdiction="US",
                  language="en", edition="USC 2024", extraction="verify/1, HTML statute field",
                  effective_from=None, effective_to=None, comparisons=checks, controls=controls)
    write_json(run / "checks.json", result)
    if (not all(item["equal"] for item in checks) or not controls
            or any([item[k]["status"] for k in ("house", "removed", "both")]
                   != ["resolved", "unresolved", "ambiguous"] for item in controls)):
        raise ValueError("Inspect checks.json for discrepancies")
    print(f"Matched {len(checks)} normalized bodies. Verified {len(controls)} removal and edition tests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", action="store_true", help="Cache annual HTML only")
    parser.add_argument("--run", type=Path, default=Path("runs/m1"))
    parser.add_argument("--cache", type=Path, default=Path("data"))
    args = parser.parse_args()
    inputs = json.loads(Path(__file__).with_name("govinfo.json").read_bytes())
    if args.acquire:
        for entry in inputs:
            print(acquire(entry, args.cache))
    else:
        check(args.run, args.cache, {s["document"]: s for s in inputs})
