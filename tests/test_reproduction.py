import json
import unittest
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from interop.acquisition import acquire
from interop.adapters.ogp import read_pdf
from interop.adapters.uslm import iter_records, iter_release
from interop.evidence import publish, select
from interop.profiles.legislation import geographic_definitions
from interop.reproduce import reproduce

FIXTURES = Path(__file__).parent / "fixtures"
XML = (FIXTURES / "structured.xml").read_bytes()
PDF = FIXTURES / "synthetic.pdf"


def pin(content):
    return {"size": len(content), "sha256": sha256(content).hexdigest()}


class StructureTests(unittest.TestCase):
    def test_parent_spans_footnotes_repeated_numbers_and_embedded_ref(self):
        skipped = []
        first, second = iter_records(BytesIO(XML), skipped=skipped)
        self.assertEqual(first["ancestors"], ["/us/usc/t999", "/us/usc/t999/ch3"])
        self.assertEqual([row["reason"] for row in skipped],
                         ["quotedContent", "transferred", "no_body"])
        self.assertIn("Puerto Rico. (1)", first["text"])
        self.assertNotRegex(first["text"], r"Editorial|Reserved|Former|5")
        self.assertEqual(first["exclusions"]["footnoteRef"], 1)
        spans = first["spans"]
        paragraphs = [s for s in spans if s["tag"] == "paragraph"]
        self.assertEqual([s["identifier"] for s in paragraphs], ["/us/usc/t999/s31/1"] * 2)
        self.assertLess(paragraphs[0]["end"], paragraphs[1]["start"])
        ref = next(s for s in spans if s["tag"] == "ref")
        self.assertEqual(ref["href"], second["locator"])
        self.assertEqual(first["text"][ref["start"]:ref["end"]], "section 32")
        self.assertEqual(spans[ref["parent"]]["value"], "A")
        for span in spans:
            if span["parent"] is not None:
                parent = spans[span["parent"]]
                self.assertLessEqual(parent["start"], span["start"])
                self.assertGreaterEqual(parent["end"], span["end"])

    def test_no_geographic_leakage_from_other_paragraphs_or_sentences(self):
        first, second = iter_records(BytesIO(XML))
        self.assertEqual(geographic_definitions(first)[0]["clues"], ["pr_name"])
        self.assertEqual(geographic_definitions(second)[0]["clues"], ["state_count"])
        for replacement in ("means the region. See Puerto Rico", "does not include Puerto Rico",
                            "means a listed area", "means a region; Puerto Rico is separate"):
            altered = XML.replace(b"means the fifty States", replacement.encode())
            self.assertFalse(geographic_definitions(list(iter_records(BytesIO(altered)))[1]))

    def test_wrong_title_publication_and_locator(self):
        spec = dict(document="/us/usc/t999", publication="Test A")
        for data in (XML.replace(b"Test A", b"Another"), XML.replace(b"t999", b"t888"),
                     XML.replace(b"t999/s31", b"t998/s31")):
            with self.assertRaises(ValueError):
                list(iter_records(BytesIO(data), spec=spec))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.cache = Path(work.name)
        self.out = self.cache / "out"

    def release(self, publication="Test A", xml=XML):
        data = xml.replace(b"Test A", publication.encode())
        path = self.cache / "test.zip"
        with ZipFile(path, "w") as z:
            z.writestr("title.xml", data)
        spec = dict(document="/us/usc/t999", publication=publication, edition=publication,
                    source_url="https://example.org/title.zip", media_type="application/zip",
                    member=dict(name="title.xml", **pin(data)), **pin(path.read_bytes()))
        acquire(spec, self.cache, local=path)
        return spec

    def test_wrong_zip_wrong_member_and_corrupt_member(self):
        spec = self.release()
        for change in (dict(name="wrong"), dict(size=3), dict(sha256="00")):
            broken = dict(spec, member={**spec["member"], **change})
            with self.assertRaises(ValueError):
                list(iter_release(self.cache / "test.zip", broken, []))
        with self.assertRaisesRegex(ValueError, "Damaged"):
            list(iter_release(PDF, spec, []))

    @unittest.skipUnless(find_spec("pypdf"), "requires requirements-pdf.txt")
    @patch("interop.acquisition.urlopen", side_effect=AssertionError("network access"))
    def test_real_file_formats_offline_removal_and_second_edition(self, _):
        pdf = dict(document="/pr/ley/2020/8", printed_date="2020-04-09", edition="OGP, rev. 2023-03-05",
                   source_url="https://example.org/law.pdf", media_type="application/pdf",
                   **pin(PDF.read_bytes()))
        acquire(pdf, self.cache, local=PDF)
        with self.assertRaisesRegex(ValueError, "edition mismatch"):
            read_pdf(PDF, dict(pdf, edition="different"))
        focus = {"passages": ["/pr/ley/2020/8/art/1", "/pr/ley/2020/8/art/1/b"],
                 "additional_sections": []}
        a = self.release()
        stats = reproduce(pdf, [a], self.cache, self.out)
        self.assertEqual(stats["puerto_rico"]["usc_resolution"]["resolved"], 2)
        self.assertEqual(stats["federal"]["repeated_subdivision_ids"], 1)
        packet = select(self.out, focus)
        self.assertEqual([p["citations"][0]["status"] for p in packet["passages"]],
                         ["resolved", "resolved"])
        self.assertEqual([x["page"] for x in packet["passages"][1]["lines"]], [1, 2])
        obs = packet["sections"][0]["observations"]
        self.assertEqual(obs[0]["introductions"][0]["text"], "In this subchapter:")
        self.assertEqual(obs[1]["kind"], "condition_wording")
        selection = self.cache / "focus.json"
        selection.write_text(json.dumps(focus), encoding="utf8")
        publish(self.out, selection)
        self.assertEqual(packet, json.loads((self.out / "evidence.json").read_bytes()))
        before = (self.out / "sections.jsonl").read_bytes()
        reproduce(pdf, [a], self.cache, self.out)
        self.assertEqual(before, (self.out / "sections.jsonl").read_bytes())
        with self.assertRaisesRegex(ValueError, "Duplicate section"):
            reproduce(pdf, [a, a], self.cache, self.out)
        self.assertEqual(before, (self.out / "sections.jsonl").read_bytes())

        start = XML.index(b'<section identifier="/us/usc/t999/s32">')
        end = XML.index(b"</section>", start) + len(b"</section>")
        removed = self.release("Missing", XML[:start] + XML[end:])
        reproduce(pdf, [removed], self.cache, self.out)
        packet = select(self.out, focus)
        hit = packet["passages"][1]["citations"][0]
        self.assertEqual((hit["status"], hit["candidates"]), ("unresolved", []))
        self.assertEqual(len(packet["sections"]), 1)

        reproduce(pdf, [a, self.release("Test B")], self.cache, self.out)
        packet = select(self.out, focus)
        hit = packet["passages"][1]["citations"][0]
        self.assertEqual(hit["status"], "ambiguous")
        self.assertEqual(len(set(hit["candidates"])), 2)
        self.assertEqual(len(packet["sections"]), 4)
