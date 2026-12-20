"""Domain-neutral units, exact evidence offsets and candidate references."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, fields
from hashlib import sha256
import re
from unicodedata import normalize
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Unit:
    id: str
    locator: str
    pinpoint: str
    language: str
    source: str
    edition: str
    kind: str
    text: str

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field.name} must be a nonblank string")
        if self.kind not in {"excerpt", "uslm_section", "synthetic"}:
            raise ValueError(f"Invalid kind for {self.id}")
        if not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]+)*", self.language):
            raise ValueError(f"Invalid language tag for {self.id}")
        if self.kind == "synthetic":
            if not self.source.startswith("urn:example:"):
                raise ValueError("Synthetic sources require an example URN")
        elif (not self.source.startswith("https://") or not urlsplit(self.source).hostname
              or re.search(r'[\s<>]', self.source)):
            raise ValueError(f"Expected HTTPS source for {self.id}")


def load_units(rows: list[dict]) -> list[Unit]:
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array of units")
    keys = {field.name for field in fields(Unit)}
    units = []
    for number, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError(f"Unit {number} must have exactly {sorted(keys)}")
        units.append(Unit(**row))
    check_ids(units)
    return units


def check_ids(units: list[Unit]) -> None:
    if not units or len({u.id for u in units}) != len(units):
        raise ValueError("Supply at least one unit and use unique IDs")


@dataclass(frozen=True)
class Rule:
    label: str
    pattern: re.Pattern
    target: str | None = None  # Optional template populated from named regex captures.


def phrases(label: str, *aliases: str) -> Rule:
    """Group surface forms for search while keeping their original spellings."""
    forms = {normalize(form, text) for text in aliases for form in ("NFC", "NFD")}
    choices = sorted(forms, key=lambda value: (-len(value), value))
    pattern = "|".join(r"\s+".join(map(re.escape, term.split())) for term in choices)
    return Rule(label, re.compile(r"(?<!\w)(?:" + pattern + r")(?![\w\u0300-\u036f])", re.IGNORECASE))


@dataclass(frozen=True)
class Profile:
    name: str
    rules: tuple[Rule, ...]


def find_hits(text: str, profile: Profile, index: Mapping[str, list[str]]) -> list[dict]:
    """Scan a single string against an existing collection index."""
    hits = []
    for rule in profile.rules:
        for match in rule.pattern.finditer(text):
            hit = dict(label=rule.label, start=match.start(), end=match.end(),
                       surface=match.group())
            if rule.target is not None:
                locator = rule.target.format(**match.groupdict())
                hit.update(target=locator, candidates=index.get(locator, []))
            hits.append(hit)
    return sorted(hits, key=lambda h: (h["start"], h["end"], h["label"]))


def scan(units: Iterable[Unit], profile: Profile) -> dict:
    """Return all units, including those with no match. Preserve input order."""
    units = list(units)
    check_ids(units)
    index = defaultdict(list)
    for unit in units:
        index[unit.locator].append(unit.id)

    results = []
    for unit in units:
        results.append({
            **asdict(unit),
            "text_sha256": sha256(unit.text.encode("utf-8")).hexdigest(),
            "hits": find_hits(unit.text, profile, index),
        })
    return {"version": 1, "profile": profile.name, "review_status": "unreviewed",
            "units": results}
