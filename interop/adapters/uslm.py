"""Extract search text from trusted, unpacked House U.S. Code USLM title files.

This is a section-level projection. It flattens tables and white space, keeps
subdivision labels and headings, and omits designated editorial and amendment
blocks. It cannot determine which version of a provision governs on a date.
Keep the original XML for source verification and pinpoint citations.
"""

from collections.abc import Iterator
from pathlib import Path
from xml.etree import ElementTree as ET


_NS = "{http://xml.house.gov/schemas/uslm/1.0}"
_SECTION = _NS + "section"
_EXCLUDE = {
    "toc", "sourceCredit", "sourceCredits", "notes", "note", "annotation",
    "annotations", "footnote", "quotedContent", "quotedStructure", "amendingAction",
}
_BLOCKS = {
    "num", "heading", "chapeau", "content", "continuation", "p", "subsection",
    "paragraph", "subparagraph", "clause", "subclause", "item", "subitem",
    "row", "column", "tr", "td", "th", "br",
}


def _excluded(node: ET.Element) -> bool:
    return (
        node.tag.rpartition("}")[2] in _EXCLUDE
        or node.get("status", "").lower() in {"repealed", "reserved", "omitted"}
    )


def _pieces(node: ET.Element) -> Iterator[str]:
    # Preserve adjacency across inline markup. Joining itertext() with spaces
    # would split words and add spaces before punctuation.
    yield node.text or ""
    for child in node:
        tag = child.tag.rpartition("}")[2]
        label = node.tag == _SECTION and tag in {"num", "heading"}
        if not label and child.tag != _SECTION and not _excluded(child):
            if tag in _BLOCKS:
                yield " "
            yield from _pieces(child)
            if tag in _BLOCKS:
                yield " "
        yield child.tail or ""


def _text(node: ET.Element) -> str:
    return " ".join("".join(_pieces(node)).split())


def iter_sections(path: Path) -> Iterator[dict[str, str]]:
    """Yield locator, heading and text. Exhaust the iterator to validate the file."""
    stack: list[ET.Element] = []
    section = None
    found = False
    with path.open("rb") as stream:
        for event, node in ET.iterparse(stream, events=("start", "end")):
            if event == "start":
                if (
                    section is None
                    and node.tag == _SECTION
                    and any(p.tag == _NS + "main" for p in stack)
                    and not any(_excluded(p) for p in stack)
                    and not _excluded(node)
                ):
                    section = node
                stack.append(node)
                continue

            stack.pop()
            if node is section:
                section = None
                text = _text(node)
                if text:
                    locator = node.get("identifier", "").strip()
                    if not locator:
                        raise ValueError("USLM section with text has no identifier")
                    heading = node.find(_NS + "heading")
                    found = True
                    yield {
                        "locator": locator,
                        "heading": _text(heading) if heading is not None else "",
                        "text": text,
                    }
            if section is None and stack:
                # Release completed subtrees. Keep the open section intact.
                stack[-1].remove(node)
    if not found:
        raise ValueError(f"No usable House USLM sections in {path}")
