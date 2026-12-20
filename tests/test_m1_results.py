"""Integrity checks on the small published packet, independent of the M0 excerpts."""

from hashlib import sha256
import json
from pathlib import Path
import unittest

from interop.evidence import render
from research.m1.verify import annual_body


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "m1"


def load(name):
    return json.loads((RESULTS / name).read_bytes())


class PublishedResultsTests(unittest.TestCase):
    def test_article_citations_and_source_pins(self):
        evidence = load("evidence.json")
        self.assertEqual(evidence["missing"], [])
        self.assertEqual(render(evidence), (RESULTS / "evidence.md").read_text(encoding="utf-8"))
        sources = load("sources.json")
        for source, name in zip(sources, ("ley64", "title42"), strict=True):
            spec = json.loads((ROOT / "sources" / f"{name}.json").read_bytes())
            self.assertEqual(spec, {k: source[k] for k in spec})
            self.assertEqual(spec["sha256"], source["acquisition"]["sha256"])
        opening, d = evidence["passages"]
        self.assertEqual(opening["heading"]["lpra"][0]["surface"], "1 L.P.R.A. § 882")
        sections = {s["id"] for s in evidence["sections"]}
        for row, sub, target in ((opening, "", "15002"), (d, "d", "15043")):
            self.assertEqual((row["article"], row["subdivision"]), ("2", sub))
            self.assertEqual({line["page"] for line in row["lines"]}, {4})
            self.assertEqual(sha256(row["text"].encode()).hexdigest(), row["text_sha256"])
            hit, = row["citations"]
            self.assertEqual(hit["target"], f"/us/usc/t42/s{target}")
            self.assertEqual(row["text"][hit["start"]:hit["end"]], hit["surface"])
            self.assertEqual(hit["status"], "resolved")
            candidate, = hit["candidates"]
            self.assertIn(candidate, sections)
            self.assertEqual(candidate, hit["target"] + "@" + sources[1]["member"]["sha256"])

    def test_scope_exception_and_independent_count(self):
        sections = load("evidence.json")["sections"]
        obs = {o["locator"]: o for s in sections for o in s["observations"]}
        inclusion = obs["/us/usc/t42/s15002/28"]
        self.assertEqual(inclusion["match"]["predicate"], "includes")
        self.assertEqual(inclusion["match"]["term"], "State")
        self.assertEqual(inclusion["introductions"][0]["hits"][0]["label"], "scope")
        self.assertTrue({"pr_name", "exception"} <= {h["label"] for h in inclusion["hits"]})
        self.assertEqual(obs["/us/usc/t42/s15043/a"]["kind"], "condition_wording")
        ssi = obs["/us/usc/t42/s1382c/e"]
        self.assertNotIn("puerto rico", ssi["text"].lower())
        self.assertEqual(ssi["match"]["clues"], ["state_count"])
        self.assertEqual([s["locator"] for s in sections if not s["linked"]], ["/us/usc/t42/s1382c"])
        for item in obs.values():
            self.assertEqual(len(item["text"]), item["end"] - item["start"])
            for hit in item["hits"]:
                self.assertEqual(hit["surface"], item["text"][hit["start"]:hit["end"]])

    def test_real_edition_controls_and_comparisons(self):
        checks = load("checks.json")
        self.assertEqual(len(checks["controls"]), 2)
        self.assertEqual(len(checks["comparisons"]), 3)
        for comparison in checks["comparisons"]:
            self.assertTrue(comparison["equal"])
            self.assertEqual(comparison["house_normalized_sha256"],
                             comparison["annual_normalized_sha256"])
        for row in checks["controls"]:
            self.assertEqual(row["removed"], {"status": "unresolved", "candidates": []})
            self.assertEqual(row["both"]["status"], "ambiguous")
            self.assertEqual(len(set(row["both"]["candidates"])), 2)

    def test_annual_check_rejects_an_unrelated_file(self):
        with self.assertRaisesRegex(ValueError, "identity"):
            annual_body(RESULTS / "evidence.md", "/us/usc/t999/s2")
