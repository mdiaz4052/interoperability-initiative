from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


def cli(*args, check=True):
    return subprocess.run([sys.executable, "-m", "interop", *args], cwd=ROOT,
                          capture_output=True, encoding="utf-8", check=check)


class CommandTests(unittest.TestCase):
    def test_published_examples_reproduce_exactly(self):
        for name in ("legislation", "claims"):
            with self.subTest(profile=name):
                result = cli("scan", f"examples/{name}.json", "--profile", name)
                self.assertEqual(result.stdout,
                                 (ROOT / f"examples/{name}.md").read_text(encoding="utf-8"))

    def test_xml_to_json_to_scan(self):
        path = ROOT / "tests/fixtures/uslm.xml"
        result = cli("uslm", path, "--source", "urn:example:title", "--edition", "v1")
        units = json.loads(result.stdout)
        self.assertEqual(len(units), 2)
        self.assertTrue(units[0]["id"].endswith(sha256(path.read_bytes()).hexdigest()))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "units.json"
            for encoding in ("utf-8", "utf-8-sig", "utf-16"):
                path.write_text(result.stdout, encoding=encoding)
                report = json.loads(cli("scan", path, "--json").stdout)
                self.assertEqual([h["label"] for h in report["units"][0]["hits"]],
                                 ["definition", "pr_name"])
                self.assertEqual(report["units"][1]["hits"], [])

    def test_invalid_input_without_partial_output(self):
        result = cli("scan", "examples/claims.md", check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
