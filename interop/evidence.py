"""Select a compact review packet after extraction and resolution have finished."""

import json
from pathlib import Path

from .acquisition import write_json
from .core import find_hits
from .profiles.legislation import PROFILE
from .report import escape


def _excerpt(section, span):
    text = section["text"][span["start"]:span["end"]]
    return dict(start=span["start"], end=span["end"], text=text, hits=find_hits(text, PROFILE, {}))


def _observations(section):
    spans = section["spans"]
    for definition in section["definitions"]:
        span = spans[definition["span_index"]]
        ancestors = {None}
        parent = span["parent"]
        while parent is not None:
            ancestors.add(parent)
            parent = spans[parent]["parent"]
        introductions = [_excerpt(section, s) for s in spans if s["tag"] == "chapeau"
                         and s["parent"] in ancestors and s["end"] <= span["start"]]
        yield dict(kind="candidate_definition", locator=span["identifier"],
                   match=definition, introductions=introductions, **_excerpt(section, span))

    for i, span in enumerate(spans):
        if span["tag"] == "chapeau":
            excerpt = _excerpt(section, span)
            if any(hit["label"] == "condition" for hit in excerpt["hits"]):
                parent = span["parent"]
                locator = spans[parent]["identifier"] if parent is not None else section["locator"]
                yield dict(kind="condition_wording", locator=locator, span_index=i, **excerpt)


def select(run: Path, selection: dict) -> dict:
    sources = json.loads((run / "sources.json").read_bytes())
    rows = json.loads((run / "relationships.json").read_bytes())
    selected = [r for r in rows if r["locator"] in selection["passages"]]
    targets = {key for row in selected for hit in row["citations"]
               for key in hit.get("candidates", [])}
    additional = set(selection["additional_sections"])
    federal = []
    with (run / "sections.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            section = json.loads(line)
            if section["id"] in targets or section["locator"] in additional:
                federal.append(dict(id=section["id"], locator=section["locator"],
                                    linked=section["id"] in targets,
                                    heading=section["heading"], ancestors=section["ancestors"],
                                    section_sha256=section["text_sha256"],
                                    observations=list(_observations(section))))
    missing = (set(selection["passages"]) - {r["locator"] for r in selected}
               | additional - {r["locator"] for r in federal}
               | targets - {r["id"] for r in federal})
    federal.sort(key=lambda s: not s["linked"])
    return dict(version=1, review_status="unreviewed",
                sources=[dict(document=s["document"], edition=s["edition"], url=s["source_url"],
                              archive_url=s.get("archive_url"),
                              digest=s.get("member", s)["sha256"]) for s in sources],
                passages=selected, sections=federal, missing=sorted(missing))


def _address(locator):
    if not locator:
        return "Unnumbered passage"
    _, _, _, title, section, *suffix = locator.split("/")
    return f"{title[1:]} U.S.C. § {section[1:]}" + "".join(f"({s})" for s in suffix)


def _clues(item):
    context = [*item.get("introductions", []), item]
    forms = [f"“{escape(h['surface'])}”" for part in context for h in part["hits"]]
    return "Matched wording · " + ", ".join(dict.fromkeys(forms))


def render(packet: dict) -> str:
    pr, *usc = packet["sources"]
    lines = [
        "# Legislative evidence for review", "",
        "The Spanish passages lead to candidate U.S. Code sections. A single section match "
        "does not establish which edition governs, the scope of a definition or a need for amendment.",
        "",
        f"[Ley {pr['document'].split('/')[-1]}-{pr['document'].split('/')[-2]}]({pr['url']})"
        f" · {pr['edition']}",
    ]
    if pr["archive_url"]:
        lines[-1] += f" · [Archived PDF]({pr['archive_url']})"
    for source in usc:
        lines += ["", f"[House USLM]({source['url']}) · {source['edition']}"]
    if packet["missing"]:
        lines += ["", "**Missing from this run** " + ", ".join(map(escape, packet["missing"]))]
    lines += ["", "## Puerto Rico"]
    for row in packet["passages"]:
        number = row["article"]
        suffix = "".join(f"({s})" for s in row["subdivision"].split("/") if s)
        pages = sorted({line["page"] for line in row["lines"]})
        label = suffix or ", inicio"
        lines += ["", f"### [Artículo {number}{label}]({pr['url']}#page={pages[0]})"
                  f" · pág. {', '.join(map(str, pages))}", ""]
        if row["heading"]:
            lines += [escape(row["heading"]["text"]), ""]
        lines += ["> " + escape(row["text"]), ""]
        for hit in row["citations"]:
            target = ""
            if hit.get("candidates"):
                target = " → " + _address(hit["target"])
                if len(hit["candidates"]) > 1:
                    target += f" ({len(hit['candidates'])} candidates)"
            lines.append(f"- {escape(hit['surface'])} · {hit['start']}–{hit['end']} "
                         f"· **{hit['status']}**{target}")
    lines += ["", "## Federal wording", "",
              "These passages come from the candidate sections and any additional sections "
              "specified in the review selection. Each scope phrase stays with its source."]
    for section in packet["sections"]:
        lines += ["", f"### {_address(section['locator'])} · {escape(section['heading'])}"]
        if not section["linked"]:
            lines += ["", "Selected separately for review. No citation from the selected passages."]
        if len(usc) > 1:
            lines += ["", "XML SHA-256 " + section["id"].split("@")[-1]]
        if not section["observations"]:
            lines += ["", "No matching geographic definition or introductory condition."]
        for item in section["observations"]:
            lines += ["", f"**{_address(item['locator'])}** · {item['kind'].replace('_', ' ')}"
                      f" · section span {item['start']}–{item['end']}", ""]
            for intro in item.get("introductions", []):
                lines += ["> " + escape(intro["text"]), ""]
            lines += ["> " + escape(item["text"]), "", _clues(item)]
            if item["kind"] == "candidate_definition":
                labels = {h["label"] for h in item["hits"]}
                if "state_count" in labels and "pr_name" not in labels:
                    lines += ["", "The count appears without a literal Puerto Rico or Porto Rico "
                              "match in this subdivision. Geographic applicability needs review."]
    lines += ["", "The [JSON evidence](evidence.json) preserves source identities and offsets. "
              "Section spans address normalized section text. Citation and tag offsets address "
              "their enclosing passage. All count Unicode code points from zero, end exclusive.",
              "See the [source manifest](sources.json) for retrieval details."]
    return "\n".join(lines) + "\n"


def publish(run: Path, selection: Path) -> dict:
    packet = select(run, json.loads(selection.read_bytes()))
    write_json(run / "evidence.json", packet)
    (run / "evidence.md").write_text(render(packet), encoding="utf-8", newline="\n")
    return dict(passages=len(packet["passages"]), sections=len(packet["sections"]),
                missing=packet["missing"])
