"""Exercise the standalone GAO scorer as a command-line user."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks" / "gao-14-31"
HEADER = "id,prediction\n"


class ScoreTests(unittest.TestCase):
    def run_score(self, data):
        with tempfile.TemporaryDirectory() as temp:
            csv_path = Path(temp) / "predictions.csv"
            csv_path.write_text(data, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(BENCHMARK / "score.py"), str(csv_path)],
                capture_output=True,
                text=True,
            )

    def test_counts_and_order_independence(self):
        rows = ["gao-21,abstain", "gao-02,likely_unchanged", "gao-13,indirect_eligibility"]
        result = self.run_score(HEADER + "\n".join(rows))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.run_score(HEADER + "\n".join(reversed(rows))).stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["total"], 29)
        self.assertEqual(report["correct"], 1)
        self.assertEqual(report["covered"], 2)
        self.assertEqual(report["coverage"], 2 / 29)
        self.assertEqual(report["explicit_abstentions"], ["gao-21"])
        self.assertEqual(len(report["missing_ids"]), 26)
        self.assertNotIn("gao-21", report["missing_ids"])
        matrix = report["confusion_matrix"]
        self.assertEqual(matrix["likely_change"]["likely_unchanged"], 1)
        self.assertEqual(matrix["indirect_eligibility"]["abstain"], 2)
        self.assertEqual(sum(row["abstain"] for row in matrix.values()), 27)
        self.assertEqual(sum(sum(row.values()) for row in matrix.values()), 29)

    def test_header_only(self):
        report = json.loads(self.run_score(HEADER).stdout)
        self.assertEqual(report["coverage"], 0)
        self.assertEqual(report["correct"], 0)
        self.assertEqual(len(report["missing_ids"]), 29)
        self.assertEqual(report["explicit_abstentions"], [])

    def test_invalid_input_is_never_scored(self):
        cases = {
            "exact header": (BENCHMARK / "programs.csv").read_text(encoding="utf-8"),
            "duplicate": HEADER + "gao-01,abstain\ngao-01,likely_change",
            "unknown": HEADER + "gao-30,abstain",
            "invalid prediction": HEADER + "gao-01,other",
            "two fields": HEADER + "gao-01,abstain,extra",
        }
        for reason, data in cases.items():
            with self.subTest(reason=reason):
                result = self.run_score(data)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)
