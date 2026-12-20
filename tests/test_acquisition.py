import unittest
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

from interop.acquisition import acquire, cached, paths


class Response(BytesIO):
    status = 200
    headers = {}

    def geturl(self):
        return "https://example.org/file"


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.cache = Path(work.name)
        self.spec = dict(document="test", media_type="application/pdf", size=4,
                         sha256=sha256(b"test").hexdigest(), source_url="https://example.org/pdf",
                         archive_url="https://example.org/archive")
        self.original, self.receipt = paths(self.spec, self.cache)
        self.request = patch("interop.acquisition.urlopen").start()
        patch("interop.acquisition.time.sleep").start()
        self.addCleanup(patch.stopall)

    def test_retry_then_cached_offline(self):
        self.request.side_effect = [HTTPError("url", 503, "unavailable", {}, None),
                                    Response(b"te"), Response(b"test")]
        result = acquire(self.spec, self.cache, archive=True)
        self.assertEqual(result["url"], self.spec["archive_url"])
        self.assertEqual(result["attempts"], 3)
        self.assertEqual(result["failures"], ["HTTP 503", "IncompleteRead"])
        self.assertEqual(self.request.call_args.kwargs["timeout"], 30)
        self.assertEqual(acquire(self.spec, self.cache), dict(result, cache_hit=True))
        self.assertEqual(self.request.call_count, 3)

    def test_failure_is_bounded_and_no_silent_archive(self):
        self.request.side_effect = TimeoutError()
        with self.assertRaisesRegex(OSError, "3 attempts"):
            acquire(self.spec, self.cache)
        self.assertEqual(self.request.call_count, 3)
        for call in self.request.call_args_list:
            self.assertEqual(call.args[0].full_url, self.spec["source_url"])
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_corruption_never_published_or_reused(self):
        self.request.return_value = Response(b"junk")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            acquire(self.spec, self.cache)
        self.assertFalse(self.receipt.exists())
        self.request.return_value = Response(b"test")
        acquire(self.spec, self.cache)
        self.request.return_value = Response(b"large")
        with self.assertRaisesRegex(ValueError, "size"):
            acquire(self.spec, self.cache, refresh=True)
        self.assertEqual(self.original.read_bytes(), b"test")
        self.original.write_bytes(b"junk")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            cached(self.spec, self.cache)

    def test_local_verification_and_provenance(self):
        local = self.cache / "personal-name.pdf"
        local.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            acquire(self.spec, self.cache, local=local)
        local.write_bytes(b"test")
        record = acquire(self.spec, self.cache, local=local)
        self.assertIsNone(record["retrieved_utc"])
        self.assertTrue(record["imported_utc"])
        self.assertNotIn(local.name, self.receipt.read_text())
        self.request.assert_not_called()
