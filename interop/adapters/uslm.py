"""Stream House USLM. Retain section-relative spans and source identifiers."""

from collections import Counter
from collections.abc import Iterator
from hashlib import file_digest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

_NS = "{http://xml.house.gov/schemas/uslm/1.0}"
_SECTION = _NS + "section"
_EXCLUDE = {
    "toc", "sourceCredit", "sourceCredits", "notes", "note", "annotation",
    "annotations", "footnote", "quotedContent", "quotedStructure", "amendingAction",
}
_LEVELS = {"subsection", "paragraph", "subparagraph", "clause", "subclause",
           "item", "subitem", "level"}
_BLOCKS = _LEVELS | {
    "num", "heading", "chapeau", "content", "continuation", "proviso", "p",
    "row", "column", "tr", "td", "th", "br",
}


def _tag(node):
    return node.tag.rpartition("}")[2]


def _exclusion(node):
    if _tag(node) in _EXCLUDE:
        return _tag(node)
    status = node.get("status", "").lower()
    if status in {"repealed", "reserved", "omitted", "transferred"}:
        return status
    if "footnoteRef" in node.get("class", "").split():
        return "footnoteRef"
    return None


class _Projection:
    """Collapse whitespace incrementally, preserving adjacency across inline XML."""

    def __init__(self):
        self.parts = []
        self.size = 0
        self.space = False
        self.spans = []
        self.excluded = Counter()

    def append(self, raw):
        if not raw:
            return
        text = " ".join(raw.split())
        if text:
            if self.size and (self.space or raw[0].isspace()):
                self.parts.append(" ")
                self.size += 1
            self.parts.append(text)
            self.size += len(text)
        self.space = raw[-1].isspace()

    def visit(self, node, parent=None):
        tag = _tag(node)
        capture = tag in _LEVELS or tag in {"chapeau", "continuation", "proviso", "ref", "sup"}
        if capture:
            span = dict(tag=tag, start=self.size, parent=parent)
            if tag in _LEVELS:
                num = node.find(_NS + "num")
                span.update(identifier=node.get("identifier"), xml_id=node.get("id"), number=_label(num),
                            value=num.get("value") if num is not None else None)
                parent = len(self.spans)
            elif tag == "ref":
                span["href"] = node.get("href")
            self.spans.append(span)

        self.append(node.text)
        for child in node:
            name = _tag(child)
            reason = _exclusion(child)
            if reason or child.tag == _SECTION:
                self.excluded[reason or "nested_section"] += 1
            elif node.tag != _SECTION or name not in {"num", "heading"}:
                if name in _BLOCKS:
                    self.space = True
                self.visit(child, parent)
                if name in _BLOCKS:
                    self.space = True
            self.append(child.tail)
        if capture:
            span["end"] = self.size

    def finish(self):
        text = "".join(self.parts)
        for span in self.spans:
            i = span["start"]
            if i < span["end"] and text[i] == " ":
                span["start"] += 1
        return text


def _label(node) -> str:
    if node is None:
        return ""
    projection = _Projection()
    projection.visit(node)
    return projection.finish()


def _skip_reason(stack, node):
    if not any(p.tag == _NS + "main" for p in stack):
        return "outside_main"
    for parent in reversed(stack):
        if reason := _exclusion(parent):
            return reason
        if parent.tag == _SECTION:
            return "nested_section"
    return _exclusion(node)


def iter_records(stream, *, spec=None, skipped=None) -> Iterator[dict]:
    """Exhaust the iterator to validate the entire file, including its closing tags."""
    stack = []
    section = None
    found = False
    publication = None
    title = None
    for event, node in ET.iterparse(stream, events=("start", "end")):
        if event == "start":
            if not stack and node.tag != _NS + "uscDoc":
                raise ValueError("No usable House USLM root or namespace")
            if not stack and spec and node.get("identifier") != spec["document"]:
                raise ValueError("Wrong USLM document identifier")
            if node.tag == _NS + "title" and stack[-1].tag == _NS + "main":
                title = node.get("identifier")
                if spec and (title != spec["document"] or publication != spec["publication"]):
                    raise ValueError("Wrong USLM title or publication")
            if node.tag == _SECTION:
                reason = _skip_reason(stack, node)
                if reason:
                    if skipped is not None:
                        skipped.append(dict(locator=node.get("identifier"), reason=reason))
                else:
                    section = node
            stack.append(node)
            continue

        stack.pop()
        if node.tag == _NS + "docPublicationName" and stack[-1].tag == _NS + "meta":
            publication = node.text
        if node is section:
            section = None
            locator = node.get("identifier", "").strip()
            projection = _Projection()
            projection.visit(node)
            text = projection.finish()
            if text:
                if not locator or (title and not locator.startswith(title + "/s")):
                    raise ValueError(f"Missing or inconsistent USLM section identifier: {locator!r}")
                if spec and (title is None or len(stack) < 3
                             or stack[1].tag != _NS + "main" or stack[2].tag != _NS + "title"):
                    raise ValueError("Section outside the expected title")
                found = True
                yield dict(locator=locator, heading=_label(node.find(_NS + "heading")),
                           number=_label(node.find(_NS + "num")), text=text,
                           ancestors=[p.get("identifier") for p in stack[2:] if p.get("identifier")],
                           spans=projection.spans, exclusions=dict(projection.excluded))
            elif skipped is not None:
                skipped.append(dict(locator=locator, reason="no_body"))
        if section is None and stack:
            stack[-1].remove(node)
    if not found:
        raise ValueError("No usable House USLM sections")


def iter_sections(path: Path) -> Iterator[dict[str, str]]:
    """Preserve the small v1 projection for the original CLI."""
    with path.open("rb") as stream:
        for row in iter_records(stream):
            yield {k: row[k] for k in ("locator", "heading", "text")}


def iter_release(path: Path, spec: dict, skipped: list) -> Iterator[dict]:
    """Check a single pinned member without extracting archive paths to disk."""
    member = spec["member"]
    try:
        with ZipFile(path) as archive:
            if archive.namelist().count(member["name"]) != 1:
                raise ValueError("Missing or duplicate XML member")
            info = archive.getinfo(member["name"])
            if info.file_size != member["size"]:
                raise ValueError("Unexpected XML size")
            with archive.open(info) as xml:
                if file_digest(xml, "sha256").hexdigest() != member["sha256"]:
                    raise ValueError("XML member SHA-256 mismatch")
            with archive.open(info) as xml:
                yield from iter_records(xml, spec=spec, skipped=skipped)
    except BadZipFile as exc:
        raise ValueError("Damaged USLM archive") from exc
