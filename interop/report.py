"""Render the same observations that are available in JSON."""

import html
import re
from urllib.parse import quote


def escape(value: str) -> str:
    plain = " ".join(value.split())
    return re.sub(r"([\\`*_{}\[\]|~])", r"\\\1", html.escape(plain, quote=False))


def markdown(report: dict) -> str:
    units = report["units"]
    count = sum(len(row["hits"]) for row in units)
    lines = [
        f"# Evidence for review · {report['profile']}",
        "",
        f"{len(units)} units · {count} matches · {report['review_status']}",
        "",
        "Offsets count Unicode code points in the JSON text before Markdown formatting, starting at zero "
        "and excluding the end. Bracketed ellipses mark omissions. "
        "A citation points to candidate sections in this collection.",
    ]
    for unit in units:
        title = escape(unit["pinpoint"])
        if unit["kind"] != "synthetic":
            url = quote(unit["source"], safe="/:#?=.%&+-")
            title = f"[{title}]({url})"
        lines += [
            "",
            f"## {title}",
            "",
            " · ".join(escape(unit[k]) for k in ("id", "edition", "language", "kind")),
            "",
            "> " + escape(unit["text"]),
            "",
        ]
        if not unit["hits"]:
            lines.append("No matches in this profile.")
            continue
        lines.extend(["| Span | Text | Tag | Candidate units |", "| --- | --- | --- | --- |"])
        for hit in unit["hits"]:
            dest = ""
            if "target" in hit:
                dest = ", ".join(map(escape, hit["candidates"])) or "Unresolved"
                dest += f" ({escape(hit['target'])})"
            lines.append(f"| {hit['start']}–{hit['end']} | {escape(hit['surface'])} "
                         f"| `{hit['label']}` | {dest} |")
    return "\n".join(lines) + "\n"
