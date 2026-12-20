"""USC section references and geographic clues in English and Spanish."""

import re

from ..core import Profile, Rule, phrases


PREFIX = r"(?<!\w)(?P<title>[1-9][0-9]{0,2})\s*U\.?\s*S\.?\s*C\.?\s*"
# Keep subdivisions in the surface form. Resolve only to the parent section.
USC = Rule(
    "usc_citation",
    re.compile(
        PREFIX + r"(?:§\s*)?(?P<section>[0-9]+[a-z]*)(?:\([a-z0-9]+\))*"
        r"(?![\w(]|\s*[-–—])",
        re.IGNORECASE,
    ),
    "/us/usc/t{title}/s{section}",
)
# A dash might be a range or part of an identifier. Flag the prefix for review.
COMPLEX_USC = Rule(
    "usc_needs_review",
    re.compile(
        PREFIX + r"(?:§\s*§|(?:§\s*)?[0-9]+[a-z]*(?:\([a-z0-9]+\))*\s*[-–—])",
        re.IGNORECASE,
    ),
)

PROFILE = Profile("legislation/v1", (
    USC, COMPLEX_USC,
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
