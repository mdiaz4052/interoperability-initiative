"""Single-column OGP compilations with a text layer. Keep raw pages for audit."""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from unicodedata import normalize

from ..profiles.legislation import LPRA

_MONTHS = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre "
           "diciembre").split()
_DATE = r"(\d{1,2}) de (\w+) de (\d{4})"
_LAW = re.compile(r"Ley Núm\.? (\d+) de " + _DATE, re.IGNORECASE)
_REV = re.compile(r"Rev\.?\s*" + _DATE, re.IGNORECASE)
_PAGE = re.compile(r"Página (\d+) de (\d+)", re.IGNORECASE)
_ART = re.compile(r"Artículo\s+(\d+(?:\.\d+)?[a-z]?)\.?\s*[-–—]\s*", re.IGNORECASE)
_MARK = re.compile(r"(?:([a-z]|[ivx]{2,5})[.)]|\(([a-z]|\d+)\))\s+")
_EDITORIAL = re.compile(r"Nota[.:]?\s*Este documento fue compilado|Véase además la Versión Original", re.IGNORECASE)


def _iso(groups) -> str:
    day, month, year = groups
    return date(int(year), _MONTHS.index(month.lower()) + 1, int(day)).isoformat()


def _clean(text: str) -> str:
    return " ".join(normalize("NFC", text).split())


@dataclass(frozen=True)
class Line:
    page: int
    number: int
    text: str


def _passage(lines: list[Line]) -> dict:
    """Each mapped slice equals NFC and whitespace folding of one source line."""
    pieces, spans = [], []
    start = 0
    for line in lines:
        if line.text:
            end = start + len(line.text)
            spans.append(dict(page=line.page, line=line.number, start=start, end=end))
            pieces.append(line.text)
            start = end + 1
    return dict(text=" ".join(pieces), lines=spans)


def _split_body(lines, warnings):
    # Require a sequence. In Spanish "(a) Ejecutivo" can follow "Director"
    # across a line break, and i. may be either a letter or a Roman numeral.
    marks = []
    for i, line in enumerate(lines):
        if match := _MARK.match(line.text):
            label = match[1] or match[2]
            if (match[2] and i and re.search(r"\w\s*$", lines[i-1].text)
                    and (not marks or label == "a" or label.isdigit())):
                warnings.append(f"p. {line.page} line {line.number}: possible inline ({label})")
                continue
            marks.append((i, label))
    current = ""
    nested = False
    start, suffix = 0, ""
    for j, (i, label) in enumerate(marks):
        next_label = marks[j + 1][1] if j + 1 < len(marks) else ""
        if label == "i" and next_label == "ii" and current:
            nested = True
        elif len(label) == 1:
            nested = False
        if nested:
            address = f"{current}/{label}"
        else:
            expected = chr(ord(current) + 1) if len(current) == 1 else "a"
            if len(label) != 1 or (label.isalpha() and label != expected):
                warnings.append(f"p. {lines[i].page} line {lines[i].number}: check label {label}")
            current = address = label
        if any(line.text for line in lines[start:i]):
            yield suffix, _passage(lines[start:i])
        start, suffix = i, address
    if any(line.text for line in lines[start:]):
        yield suffix, _passage(lines[start:])


def _article(number, lines, warnings):
    # A title can wrap, including across the LPRA number. Some amendments
    # begin directly after the dash and have no separate title at all.
    split = next((i for i, line in enumerate(lines) if not line.text), len(lines))
    head = _passage(lines[:split])
    label = _ART.match(head["text"])
    remainder = head["text"][label.end():]
    if re.match(r"Omitid[oa]\b", remainder, re.IGNORECASE):
        return dict(number=number, heading=head, status="omitted", passages=[])
    if re.match(r"Se (?:enmienda|deroga|añade)\b", remainder, re.IGNORECASE):
        split, head = 0, None
    else:
        # Some text layers omit blank lines. A terminal LPRA parenthesis
        # can close a wrapped caption even when the body follows immediately.
        for i in range(min(split, 4)):
            candidate = _passage(lines[:i + 1])
            if (match := LPRA.pattern.search(candidate["text"])) and (
                    candidate["text"][match.end():].strip() == ")"):
                split, head = i + 1, candidate
                break
        if not any(line.text for line in lines[split:]):
            warnings.append(f"Article {number}: no separate heading boundary")
            split, head = 0, None
    if head:
        head["lpra"] = [dict(start=m.start(), end=m.end(), surface=m.group())
                        for m in LPRA.pattern.finditer(head["text"])]
    passages = [dict(subdivision=suffix, **passage)
                for suffix, passage in _split_body(lines[split:], warnings)]
    if not passages or len({p["subdivision"] for p in passages}) != len(passages):
        raise ValueError(f"Missing or duplicate passage in article {number}")
    return dict(number=number, heading=head, status="extracted", passages=passages)


def parse_pages(pages: list[str]) -> dict:
    if not pages or any(not page.strip() for page in pages):
        raise ValueError("Missing page text. Inspect layout or OCR before extraction")
    first = _clean(pages[0])
    law = _LAW.search(first)
    if not law:
        raise ValueError("Unsupported OGP law heading")
    printed = _iso(law.groups()[1:])
    document = f"/pr/ley/{printed[:4]}/{law[1]}"
    title = re.search(r'“([^”]+)”', first[:law.start()])
    revisions, warnings, articles, excluded = set(), [], [], []
    active = editorial = False
    for page, raw in enumerate(pages, 1):
        if "\ufffd" in raw:
            warnings.append(f"p. {page}: replacement character")
        footer = _PAGE.search(_clean(raw))
        if not footer or (int(footer[1]), int(footer[2])) != (page, len(pages)):
            warnings.append(f"p. {page}: check printed page sequence")
        for line_no, raw_line in enumerate(raw.splitlines(), 1):
            text = _clean(raw_line)
            reason = None
            if rev := _REV.match(text):
                revisions.add(_iso(rev.groups()))
                reason = "revision"
            elif _PAGE.match(text) or re.fullmatch(r"(?:www\.)?ogp\.pr\.gov", text, re.IGNORECASE):
                reason = "folio"
            elif re.search(r"\[Ley \d+-\d{4}\]$", text, re.IGNORECASE):
                reason = "running_title"
            elif _EDITORIAL.match(text) or editorial:
                editorial = True
                reason = "editorial"
            elif re.match(r"Decrétase por la Asamblea Legislativa", text, re.IGNORECASE):
                active = True
                reason = "enacting_clause"
            elif not active:
                reason = "front_matter"
            elif match := _ART.match(text):
                articles.append((match[1], []))
            elif not articles:
                reason = "before_first_article"
            if reason:
                if text:
                    excluded.append(dict(page=page, line=line_no, reason=reason))
                continue
            if re.match(r"Artículo\s+\d", text, re.IGNORECASE) and not _ART.match(text):
                warnings.append(f"p. {page} line {line_no}: possible unparsed article")
            articles[-1][1].append(Line(page, line_no, text))

    if len(revisions) != 1 or not articles or len({a for a, _ in articles}) != len(articles):
        raise ValueError("Expected one revision, enacting clause and distinct numbered articles")
    results = []
    for position, (number, lines) in enumerate(articles, 1):
        if str(position) != number:
            warnings.append(f"Check article sequence at {number}")
        results.append(_article(number, lines, warnings))
    return dict(document=document, title=title[1] if title else None, printed_date=printed,
                edition="OGP, rev. " + revisions.pop(), pages=pages, excluded=excluded,
                warnings=warnings, articles=results)


def read_pdf(path: Path, spec: dict) -> dict:
    try:
        import pypdf
    except ImportError as exc:
        raise ValueError("Install requirements-pdf.txt for PDF ingestion") from exc
    try:
        reader = pypdf.PdfReader(path)
        result = parse_pages([page.extract_text() for page in reader.pages])
    except pypdf.errors.PyPdfError as exc:
        raise ValueError(f"Cannot read PDF: {exc}") from exc
    for key in ("document", "printed_date", "edition"):
        if result[key] != spec[key]:
            raise ValueError(f"PDF {key} mismatch: {result[key]}")
    result["extraction"] = f"interop.ogp/1, pypdf {pypdf.__version__}, plain text, NFC"
    return result
