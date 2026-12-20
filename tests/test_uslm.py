import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError

from interop.adapters.uslm import iter_sections


FIXTURE = Path(__file__).parent / "fixtures" / "uslm.xml"


class USLMTests(unittest.TestCase):
    def parse(self, xml):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "title.xml"
            path.write_text(xml, encoding="utf-8")
            return list(iter_sections(path))

    def test_sections_preserve_words_and_omit_editorial_text(self):
        self.assertEqual(list(iter_sections(FIXTURE)), [
            {
                "locator": "/us/usc/t999/s1",
                "heading": "Example scope",
                "text": "For this title, (a) the example includes Puerto Rico. (b) See section 2.",
            },
            {"locator": "/us/usc/t999/s2", "heading": "", "text": "First. Second."},
        ])

    def test_empty_and_wrong_namespace_rejected(self):
        xml = FIXTURE.read_text(encoding="utf-8")
        for body in ("<root/>", xml.replace("schemas/uslm/1.0", "other")):
            with self.subTest(body=body[:12]), self.assertRaisesRegex(ValueError, "No usable"):
                self.parse(body)

    def test_missing_identifier_rejected(self):
        xml = FIXTURE.read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "identifier"):
            self.parse(xml.replace('identifier="/us/usc/t999/s1"', ""))

    def test_truncated_title_rejected_even_after_valid_sections(self):
        xml = FIXTURE.read_text(encoding="utf-8")
        with self.assertRaises(ParseError):
            self.parse(xml.split("</title>")[0])
