"""USC section references and geographic clues in English and Spanish."""

import re

from ..core import Profile, Rule, find_hits, phrases


CODE = r"\s*U\.?\s*S\.?\s*C\.?\s*"
PREFIX = r"(?<!\w)(?P<title>[1-9][0-9]{0,2})" + CODE
NUMBER = r"(?P<section>[0-9]+[a-z]*)"
SUBDIVISIONS = r"(?:\s*\([a-z0-9]+\))*"
ADDRESS = r"(?:§\s*)?(?P<bracket>\[)?" + NUMBER + r"(?(bracket)\])" + SUBDIVISIONS
RANGE = (r"\s*(?:[-–—]|(?:\b(?:to|through|a|hasta|y|and)\b|,)\s*(?:§\s*)?"
         r"(?!\d+" + CODE + r")(?=[0-9(]))")
# Keep subdivisions in the surface form. Resolve only to the parent section.
USC = Rule(
    "usc_citation",
    re.compile(
        PREFIX + ADDRESS + r"(?![\w\]]|\s*\(|" + RANGE + r")",
        re.IGNORECASE,
    ),
    "/us/usc/t{title}/s{section}",
)
# A dash could be part of an identifier. Never join just the first number.
COMPLEX_USC = Rule(
    "usc_needs_review",
    re.compile(
        PREFIX + r"(?:§\s*§|" + ADDRESS + RANGE + r"\s*[0-9a-z()]*)",
        re.IGNORECASE,
    ),
)
LPRA = Rule("lpra_citation", re.compile(
    r"(?<!\w)\d+\s*L\.?\s*P\.?\s*R\.?\s*A\.?\s*§?\s*\d+[a-z]*(?!\w)", re.I))
CFR = Rule("cfr_citation", re.compile(
    r"(?<!\w)\d+\s*C\.?\s*F\.?\s*R\.?\s*§?\s*\d+(?:\.\d+)?(?!\w)", re.I))

PROFILE = Profile("legislation/v1", (
    USC, COMPLEX_USC, LPRA, CFR,
    phrases("pr_name", "Puerto Rico", "Porto Rico"),
    phrases("territorial_term", "territory", "territories", "possession", "possessions",
            "territorio", "territorios", "posesión", "posesiones"),
    phrases("state_count", "50 states", "fifty states", "50 estados", "cincuenta estados"),
    phrases("scope", "in this subchapter", "for purposes of this subchapter",
            "para fines de esta ley", "para la operación de la Oficina"),
    phrases("definition", "means", "includes", "significa", "incluye", "definiciones"),
    phrases("exception", "except as otherwise provided", "except", "unless", "salvo",
            "excepto", "a menos que"),
    phrases("condition", "in order for", "provided that", "siempre que"),
))


def citations(text: str, index: dict) -> list[dict]:
    """Distinguish textual references from joins to a single section edition."""
    results = []
    for hit in find_hits(text, PROFILE, index):
        if hit["label"] == USC.label:
            count = len(hit["candidates"])
            hit["status"] = ("unresolved" if not count else
                             "resolved" if count == 1 else "ambiguous")
        elif hit["label"] == COMPLEX_USC.label:
            hit["status"] = "needs_review"
        elif hit["label"] in {CFR.label, LPRA.label}:
            hit["status"] = "occurrence"
        else:
            continue
        results.append(hit)
    return results


# Deliberately narrow. Match a quoted defined term, optional intervening
# qualification and predicate. Inspect only the same subdivision and clause.
_TERM = re.compile(
    r'\bthe term [“"](?P<term>[^"”]{1,120})[”"](?:, [^.;]{1,100}?,)? '
    r'(?P<predicate>means|includes)\b', re.IGNORECASE)


def geographic_definitions(section: dict) -> list[dict]:
    """Find candidate geographic definitions without requiring a PR mention."""
    text = section["text"]
    spans = section["spans"]
    results = []
    for match in _TERM.finditer(text):
        # The last containing level in preorder is the innermost one.
        levels = [(i, s) for i, s in enumerate(spans) if "identifier" in s
                  and s["start"] <= match.start() and match.end() <= s["end"]]
        if not levels:
            continue
        i, span = levels[-1]
        end = next((s["start"] for s in spans[i+1:] if s["parent"] == i
                    and "identifier" in s and s["start"] >= match.end()), span["end"])
        clause = re.split(r"[.;]", text[match.end():end], maxsplit=1)[0]
        hits = find_hits(clause, PROFILE, {})
        clues = sorted({h["label"] for h in hits} & {"state_count", "pr_name"})
        if clues:
            results.append(dict(span_index=i, term=match["term"], predicate=match["predicate"],
                                start=match.start(), end=match.end() + len(clause), clues=clues))
    return results
