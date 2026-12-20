"""Acquire pinned originals independently of their readers. No implicit fallbacks."""

import json
import re
import time
from datetime import UTC, datetime
from hashlib import file_digest
from http.client import IncompleteRead
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")


def read_spec(path: Path) -> dict:
    spec = json.loads(path.read_bytes())
    if (not re.fullmatch("[0-9a-f]{64}", spec["sha256"])
            or spec["size"] <= 0 or not spec["source_url"].startswith("https://")):
        raise ValueError("Expected a pinned HTTPS source with size and SHA-256")
    return spec


def paths(spec: dict, cache: Path) -> tuple[Path, Path]:
    suffix = {"application/pdf": ".pdf", "application/zip": ".zip", "text/html": ".htm"}[spec["media_type"]]
    return cache / (spec["sha256"] + suffix), cache / (spec["sha256"] + ".json")


def verify(path: Path, spec: dict) -> None:
    if path.stat().st_size != spec["size"]:
        raise ValueError(f"Size mismatch for {spec['document']} (truncated or different edition)")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != spec["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {spec['document']}")


def cached(spec: dict, cache: Path) -> tuple[Path, dict]:
    """Offline only. Check the bytes against the supplied pin, never just a receipt."""
    original, receipt = paths(spec, cache)
    verify(original, spec)
    record = json.loads(receipt.read_bytes())
    if record["sha256"] != spec["sha256"]:
        raise ValueError("Receipt does not match the original")
    return original, record


def _copy(stream, target: Path, expected: int) -> None:
    size = 0
    with target.open("wb") as output:
        while chunk := stream.read(128 * 1024):
            size += len(chunk)
            if size > expected:
                raise ValueError("Source exceeds pinned size, check for an edition change")
            output.write(chunk)
    if size != expected:
        raise IncompleteRead(b"", expected - size)


def _download(url: str, target: Path, size: int) -> dict:
    if not url.startswith("https://"):
        raise ValueError("Expected HTTPS download URL")
    request = Request(url, headers={"User-Agent": "Interoperability-Initiative/1"})
    failures = []
    for attempt in range(1, 4):
        try:
            with urlopen(request, timeout=30) as response:
                if response.status != 200 or not response.geturl().startswith("https://"):
                    raise ValueError("Expected a complete HTTPS response")
                _copy(response, target, size)
                return dict(method="https", url=url, final_url=response.geturl(),
                            memento_datetime=response.headers.get("Memento-Datetime"),
                            attempts=attempt, failures=failures)
        except (OSError, IncompleteRead) as exc:
            if isinstance(exc, HTTPError) and exc.code not in {408, 429, 500, 502, 503, 504}:
                raise
            failures.append(f"HTTP {exc.code}" if isinstance(exc, HTTPError) else type(exc).__name__)
            if attempt == 3:
                raise OSError(f"Failed after {attempt} attempts: {failures}") from exc
            time.sleep(attempt)


def acquire(spec: dict, cache: Path, *, local: Path | None = None,
            archive: bool = False, refresh: bool = False) -> dict:
    original, receipt = paths(spec, cache)
    if not refresh and local is None and original.exists() and receipt.exists():
        return {"cache_hit": True, **cached(spec, cache)[1]}
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as work:
        temp = Path(work) / original.name
        if local is not None:
            try:
                with local.open("rb") as stream:
                    _copy(stream, temp, spec["size"])
            except IncompleteRead as exc:
                raise ValueError("Local file shorter than pinned size") from exc
            record = dict(method="local", attempts=0, failures=[])
        else:
            if archive and "archive_url" not in spec:
                raise ValueError("Source has no archive URL")
            record = _download(spec["archive_url" if archive else "source_url"], temp, spec["size"])
        verify(temp, spec)
        now = datetime.now(UTC).isoformat(timespec="seconds")
        record.update(sha256=spec["sha256"], retrieved_utc=now if local is None else None,
                      imported_utc=now if local is not None else None, verification="size+sha256")
        meta = Path(work) / receipt.name
        write_json(meta, record)
        temp.replace(original)
        meta.replace(receipt)
    return {"cache_hit": False, **record}
