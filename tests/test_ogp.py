import unittest
from unicodedata import normalize

from interop.adapters.ogp import parse_pages
from interop.profiles.legislation import citations
from interop.reproduce import link_passages

PAGES = [
    """Rev. 8 de junio de 2025 www.ogp.pr.gov Página 1 de 2
“Ley ficticia de educación”
Ley Núm. 91 de 27 de febrero de 1999
Artículo 9. — No es una disposición. 3 USC 87
Decrétase por la Asamblea Legislativa de Puerto Rico:
Artículo 1. — Definiciones. (2 L.P.R.A.
§ 40)

Véase 15 U.
S. C. § 137a.
a. La gestión del Director
(a) Ejecutivo se rige por 15 USC § 32
i. Según la ley.
ii. Excepción.
b. Véase 9""",
    """“Ley ficticia de educación” [Ley 91-1999]
Rev. 8 de junio de 2025 www.ogp.pr.gov Página 2 de 2
USC 7.
Artículo 2.- Omitido. [Véase 99 USC 999.]

Artículo 3. — Vigencia.

Desde su aprobación.
Nota. Este documento fue compilado por la Oficina. 10 USC 45.
Artículo 4. — Material editorial.""",
]


class OGPTests(unittest.TestCase):
    def test_page_and_line_provenance(self):
        pages = [normalize("NFD", page) for page in PAGES]
        doc = parse_pages(pages)
        self.assertEqual(doc["document"], "/pr/ley/1999/91")
        self.assertEqual(doc["edition"], "OGP, rev. 2025-06-08")
        self.assertEqual(doc["title"], "Ley ficticia de educación")
        first, omitted, third = doc["articles"]
        self.assertEqual(first["heading"]["lpra"][0]["surface"], "2 L.P.R.A. § 40")
        self.assertEqual([p["subdivision"] for p in first["passages"]],
                         ["", "a", "a/i", "a/ii", "b"])
        self.assertEqual(omitted["passages"], [])
        self.assertEqual(third["passages"][0]["text"], "Desde su aprobación.")
        self.assertIn("inline (a)", doc["warnings"][0])
        rows = link_passages(doc, "digest", {})
        self.assertEqual([h["target"] for row in rows for h in row["citations"]],
                         ["/us/usc/t15/s137a", "/us/usc/t15/s32", "/us/usc/t9/s7"])
        self.assertEqual([s["page"] for s in rows[4]["lines"]], [1, 2])
        for row in rows:
            for span in row["lines"]:
                raw = pages[span["page"]-1].splitlines()[span["line"]-1]
                self.assertEqual(row["text"][span["start"]:span["end"]],
                                 " ".join(normalize("NFC", raw).split()))
            for hit in row["citations"]:
                self.assertEqual(row["text"][hit["start"]:hit["end"]], hit["surface"])

    def test_unsupported_structure_and_inconsistent_revisions(self):
        for pages in ([], [""], ["Artículo 1. — Prueba."],
                      [PAGES[0].replace("Decrétase", "Texto"), PAGES[1]],
                      [PAGES[0], PAGES[1].replace("2025", "2024")],
                      [PAGES[0], PAGES[1].replace("Artículo 3", "Artículo 1")]):
            with self.subTest(pages=pages), self.assertRaises(ValueError):
                parse_pages(pages)

    def test_ranges_lists_and_incomplete_identifiers_do_not_join(self):
        for text in ("5 USC 23-26", "5 USC § 23 a 26", "5 USC 23(a) through 26",
                     "5 USC §§ 23 y 26", "5 USC § 23, 26", "5 USC 23–1",
                     "5 USC 23(a)–(b)", "5 USC 23 y 26"):
            with self.subTest(text=text):
                hits = citations(text, {"/us/usc/t5/s23": ["candidate"]})
                self.assertEqual([h["status"] for h in hits], ["needs_review"])
                self.assertNotIn("target", hits[0])
        for text in ("5 USC [23", "5 USC 23(", "X5 USC 23", "5 USC Title 23"):
            self.assertFalse(citations(text, {}))

    def test_multiple_citations_and_spaced_subdivision(self):
        pair = citations("12 USC 1, 15 USC 22", {})
        self.assertEqual([h["surface"] for h in pair], ["12 USC 1", "15 USC 22"])
        hits = citations("4 USC [44]. 1 U.\nS.C. § 12a (b)(3). 8 C.F.R. § 40.6.", {})
        self.assertEqual([h["surface"] for h in hits],
                         ["4 USC [44]", "1 U.\nS.C. § 12a (b)(3)", "8 C.F.R. § 40.6"])
        self.assertEqual(hits[1]["target"], "/us/usc/t1/s12a")
        self.assertEqual(hits[2]["status"], "occurrence")
