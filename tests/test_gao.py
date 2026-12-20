"""Integrity checks for the historical GAO-14-31 program reference."""

import csv
import unittest
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "benchmarks" / "gao-14-31" / "programs.csv"


class GaoReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            cls.columns = reader.fieldnames
            cls.rows = list(reader)

    def test_schema_and_identity(self):
        self.assertEqual(self.columns, ["id", "program", "group", "printed_page"])
        self.assertEqual(
            [row["id"] for row in self.rows],
            [f"gao-{i:02}" for i in range(1, 30)],
        )
        for row in self.rows:
            with self.subTest(program_id=row["id"]):
                self.assertNotIn(None, row, "Unexpected CSV column")
                for value in row.values():
                    self.assertTrue(value and value.strip() == value)
        self.assertEqual(len({row["program"].casefold() for row in self.rows}), 29)

    def test_highlights_categories(self):
        self.assertEqual(
            Counter(row["group"] for row in self.rows),
            {"likely_change": 11, "indirect_eligibility": 3, "likely_unchanged": 15},
        )
        self.assertEqual(
            {row["id"] for row in self.rows if row["group"] == "indirect_eligibility"},
            {"gao-13", "gao-21", "gao-22"},
        )
        self.assertEqual(
            {row["id"] for row in self.rows if row["group"] == "likely_change"},
            {f"gao-{i:02}" for i in (2, 3, 6, 7, 9, 12, 14, 15, 18, 24, 27)},
        )

    def test_figure_3_printed_pages(self):
        pages = []
        for page, row_count in enumerate((3, 4, 4, 4, 5, 4, 5), start=15):
            pages.extend([str(page)] * row_count)
        self.assertEqual([row["printed_page"] for row in self.rows], pages)

    def test_distinct_programs_and_shared_citations(self):
        programs = {row["id"]: row["program"] for row in self.rows}
        for row_id, anchor in {
            "gao-04": "SSDI",
            "gao-07": "SSI",
            "gao-13": "tenant-based",
            "gao-20": "School Lunch",
            "gao-21": "project-based",
            "gao-22": "WIC",
            "gao-25": "Operating Fund",
            "gao-28": "Capital Fund",
        }.items():
            with self.subTest(program_id=row_id):
                self.assertIn(anchor, programs[row_id])


if __name__ == "__main__":
    unittest.main()
