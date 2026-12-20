import json
import unittest
from unicodedata import normalize
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from interop.core import load_units, scan
from interop.profiles import claims, legislation
from interop.report import markdown


ROOT = Path(__file__).resolve().parents[1]


def example(name="legislation"):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.units = load_units(example())
        self.report = scan(self.units, legislation.PROFILE)
        self.rows = {r["id"]: r for r in self.report["units"]}

    def hits(self, text):
        unit = replace(self.units[0], text=text)
        return scan([unit], legislation.PROFILE)["units"][0]["hits"]

    def test_puerto_rico_citations(self):
        citations = [
            (r["id"], h["target"], h["candidates"]) for r in self.rows.values()
            for h in r["hits"] if h["label"] == "usc_citation"
        ]
        self.assertEqual(citations, [
            ("pr-64-art2", "/us/usc/t42/s15002", ["usc-15002-28"]),
            ("pr-64-art2-d", "/us/usc/t42/s15043", ["usc-15043-a"]),
        ])

    def test_inclusion_exception_and_no_literal_name(self):
        def labels(key):
            return {hit["label"] for hit in self.rows[key]["hits"]}
        self.assertEqual(labels("usc-15002-28"), {"scope", "exception", "definition", "pr_name"})
        self.assertEqual(labels("usc-1382c-e"), {"scope", "definition", "state_count"})
        self.assertEqual(labels("usc-15043-a"), {"condition"})
        self.assertEqual(self.report["review_status"], "unreviewed")

    def test_offsets_include_real_unicode_and_preserve_source(self):
        text = "🔎 ¿Qué significa Puerto\u00a0Rico? 42 U.S.C. § 1382c(e)."
        hits = self.hits(text)
        self.assertEqual([h["surface"] for h in hits],
                         ["significa", "Puerto\u00a0Rico", "42 U.S.C. § 1382c(e)"])
        for h in hits:
            self.assertEqual(h["surface"], text[h["start"]:h["end"]])
        self.assertEqual(hits[-1]["target"], "/us/usc/t42/s1382c")
        self.assertEqual(hits[-1]["candidates"], [])

    def test_ambiguous_citations_do_not_create_targets(self):
        for text in ("42 USC §§ 15002, 15043", "42 U.S.C. § 15002–15043", "42 USC 1234a-1"):
            with self.subTest(text=text):
                hits = self.hits(text)
                self.assertEqual([h["label"] for h in hits], ["usc_needs_review"])
                self.assertNotIn("target", hits[0])

    def test_decomposed_accents_keep_original_positions(self):
        text = normalize("NFD", "sonda térmica y válvula")
        report = scan([replace(self.units[0], text=text)], claims.PROFILE)
        hits = report["units"][0]["hits"]
        self.assertEqual([h["label"] for h in hits], ["temperature_sensing", "flow_control"])
        self.assertEqual(text[hits[1]["start"]:hits[1]["end"]], normalize("NFD", "válvula"))

    def test_no_silent_selection_of_edition(self):
        other = replace(self.units[2], id="another-id", edition="another edition")
        rows = scan([*self.units, other], legislation.PROFILE)["units"]
        self.assertEqual(rows[0]["hits"][-1]["candidates"], ["usc-15002-28", "another-id"])

    def test_source_hash_and_empty_results(self):
        unit = replace(self.units[0], text="Una oración sin referencias.")
        row = scan([unit], legislation.PROFILE)["units"][0]
        self.assertEqual(row["hits"], [])
        self.assertEqual(row["text_sha256"], sha256(unit.text.encode("utf-8")).hexdigest())
        self.assertEqual(self.hits("150 statesmen, Porto Riconia, 350 States"), [])

    def test_claim_aliases_keep_direction_and_negation(self):
        r = scan(load_units(example("claims")), claims.PROFILE)
        observations = [{h["label"]: h["surface"] for h in u["hits"]} for u in r["units"]]
        self.assertEqual([obs["spatial_relation"] for obs in observations],
                         ["upstream of", "aguas abajo de", "upstream of", "upstream of"])
        self.assertTrue(all("temperature_sensing" in obs for obs in observations))
        self.assertEqual(observations[-1]["negation"], "no")
        self.assertEqual(self.hits("thermal probe upstream of the valve"), [])

    def test_invalid_records_are_rejected(self):
        first = example()[0]
        for bad in ([], {}, [1], [first, first], [dict(first, edition=" ")],
                    [dict(first, source="http://example.org")], [dict(first, text=5)],
                    [dict(first, kind="synthetic")], [dict(first, extra="unknown")]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                load_units(bad)

    def test_escape_table_and_html_in_markdown(self):
        result = scan([replace(self.units[0], text="<b>|[link](a) 42 USC 1")],
                      legislation.PROFILE)
        rendered = markdown(result)
        self.assertNotIn("<b>", rendered)
        self.assertNotIn("[link](a)", rendered)
        self.assertIn("Unresolved", rendered)
