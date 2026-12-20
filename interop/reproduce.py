"""Offline legislative extraction. The only inputs are pinned source files."""

import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .acquisition import cached, write_json
from .adapters.ogp import read_pdf
from .adapters.uslm import iter_release
from .profiles.legislation import citations, geographic_definitions


def text_hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _federal(specs, cache, out, sources):
    index = defaultdict(list)
    skipped, duplicates = [], []
    counts, exclusions, levels = Counter(), Counter(), Counter()
    with (out / "sections.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for spec in specs:
            path, receipt = cached(spec, cache)
            digest = spec["member"]["sha256"]
            omitted = []
            for row in iter_release(path, spec, omitted):
                locator = row["locator"]
                identity = f"{locator}@{digest}"
                if identity in index[locator]:
                    raise ValueError(f"Duplicate section in one XML edition: {locator}")
                index[locator].append(identity)
                row.update(id=identity, text_sha256=text_hash(row["text"]))
                counts["sections"] += 1
                exclusions.update(row["exclusions"])
                identifiers = Counter()
                for span in row["spans"]:
                    if "identifier" in span:
                        levels[span["tag"]] += 1
                        if span["identifier"]:
                            identifiers[span["identifier"]] += 1
                        else:
                            counts["missing_subdivision_ids"] += 1
                    elif span["tag"] == "ref":
                        counts["embedded_refs"] += 1
                    elif span["tag"] == "sup":
                        counts["unclassified_superscripts"] += 1
                for key, n in identifiers.items():
                    if n > 1:
                        duplicates.append(dict(section=identity, identifier=key, occurrences=n))
                row["definitions"] = geographic_definitions(row)
                counts["geographic_candidates"] += len(row["definitions"])
                stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            skipped.extend(dict(item, xml_sha256=digest) for item in omitted)
            sources.append(dict(spec, acquisition=receipt, extraction="interop.uslm/2, ElementTree",
                                verification="ZIP, member CRC, XML size and SHA-256, title and publication"))
    write_json(out / "exceptions.json", dict(skipped=skipped, repeated_identifiers=duplicates))
    counts.update(subdivisions=sum(levels.values()), repeated_subdivision_ids=len(duplicates),
                  sections_skipped=len(skipped))
    return index, dict(counts, levels=levels, exclusions=exclusions,
                       skip_reasons=Counter(item["reason"] for item in skipped))


def link_passages(document: dict, digest: str, index: dict) -> list[dict]:
    """Preserve zero-hit passages, with no edition preference."""
    rows = []
    for article in document["articles"]:
        base = f"{document['document']}/art/{article['number']}"
        for passage in article["passages"]:
            locator = (base + "/" + passage["subdivision"]).rstrip("/")
            rows.append(dict(locator=locator, id=f"{locator}@{digest}",
                             article=article["number"], heading=article["heading"],
                             **passage, text_sha256=text_hash(passage["text"]),
                             citations=citations(passage["text"], index)))
    return rows


def _local(spec, cache, out, sources, index):
    path, receipt = cached(spec, cache)
    doc = read_pdf(path, spec)
    sources.insert(0, dict(spec, acquisition=receipt, title=doc["title"], extraction=doc["extraction"],
                           verification="PDF size and SHA-256, law number, date and revision"))
    rows = link_passages(doc, spec["sha256"], index)
    write_json(out / "puerto-rico.json", doc)
    write_json(out / "relationships.json", rows)
    hits = [h for row in rows for h in row["citations"]]
    statuses = Counter(h["status"] for h in hits)
    counts = Counter(h["label"] for h in hits)
    articles = doc["articles"]
    return dict(
        pages=len(doc["pages"]), articles=len(articles), passages=len(rows),
        omitted=[a["number"] for a in articles if a["status"] == "omitted"],
        subdivisions=sum(bool(p["subdivision"]) for p in rows),
        warnings=doc["warnings"],
        lpra_headings=sum(len((a["heading"] or {}).get("lpra", [])) for a in articles),
        body_hits=counts, usc_resolution={k: statuses[k] for k in
                                          ("resolved", "unresolved", "ambiguous", "needs_review")},
    )


def reproduce(pdf: dict, releases: list[dict], cache: Path, out: Path) -> dict:
    """Validate all input before replacing any prior results."""
    start = perf_counter()
    sources = []
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as work:
        staging = Path(work)
        index, us = _federal(releases, cache, staging, sources)
        pr = _local(pdf, cache, staging, sources, index)
        summary = dict(documents=len(sources), federal=us, puerto_rico=pr)
        write_json(staging / "sources.json", sources)
        write_json(staging / "summary.json", summary)
        for artifact in staging.iterdir():
            artifact.replace(out / artifact.name)
    return dict(summary, elapsed_seconds=round(perf_counter() - start, 3))
