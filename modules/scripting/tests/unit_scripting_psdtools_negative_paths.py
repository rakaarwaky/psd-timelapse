"""Negative-path contract tests for AdapterPsdTools PSD input handling.

Guards (QA P0 t_4f4b12fb / qwen F-5):
- A corrupt .psd must surface a structured, actionable error (PsdParseError)
  with the raw psd-tools cause chained on ``__cause__`` — not a bare library
  ValueError like '8307 is not a valid ColorMode'.
- The wrapping must be consistent across validate_psd / get_psd_info /
  _load_psd (same raw-leak class).
- Distinct failure classes must keep their distinct messages:
  missing file -> FileNotFoundError, unsupported extension (.psb/.pdd) ->
  ValueError, corrupt/truncated/empty -> PsdParseError.
- A corrupt input must never leave a manifest behind (orchestrate stops
  before any write).
- _PSD_OBJECT_CACHE must stay bounded (LRU/FIFO cap, no unbounded growth).
"""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.scripting.src.capabilities_psdtools_adapter import (
    _PSD_OBJECT_CACHE,
    _PSD_OBJECT_CACHE_MAX_SIZE,
    AdapterPsdTools,
    PsdParseError,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO

_FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "fixtures"
    / "sycan-front-shirt.psd"
)


class TestNegativePathCorruptInput(unittest.TestCase):
    """Corrupt/truncated/empty .psd must raise a structured, actionable error."""

    def setUp(self) -> None:
        # Give every test a private cache so eviction/capacity tests are
        # deterministic and never observe entries from other tests.
        self._old_cache = _PSD_OBJECT_CACHE.copy()
        _PSD_OBJECT_CACHE.clear()
        self.adapter = AdapterPsdTools()
        self._tmpdir = Path(self._make_tmpdir())
        self._corrupt = self._write("corrupt.psd", b"\x00\x01\x02" + os.urandom(512) + b"\xff\xfe")
        self._truncated = self._write(
            "truncated.psd", _FIXTURE.read_bytes()[:64]
        )
        self._empty = self._write("empty.psd", b"")

    def tearDown(self) -> None:
        _PSD_OBJECT_CACHE.clear()
        _PSD_OBJECT_CACHE.update(self._old_cache)

    @staticmethod
    def _make_tmpdir() -> str:
        import tempfile

        return tempfile.mkdtemp(prefix="psd-negative-")

    def _write(self, name: str, data: bytes) -> str:
        path = self._tmpdir / name
        path.write_bytes(data)
        return str(path)

    def test_garbage_psd_raises_structured_error(self):
        """QA repro: garbage bytes must surface PsdParseError, not raw ValueError."""
        with self.assertRaises(PsdParseError) as ctx:
            self.adapter.validate_psd(self._corrupt)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIn(self._corrupt, str(ctx.exception))
        # raw psd-tools parser error must be chained as the cause
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_truncated_psd_raises_structured_error(self):
        with self.assertRaises(PsdParseError) as ctx:
            self.adapter.validate_psd(self._truncated)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIsNotNone(ctx.exception.__cause__)

    def test_empty_psd_raises_structured_error(self):
        with self.assertRaises(PsdParseError) as ctx:
            self.adapter.validate_psd(self._empty)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIsNotNone(ctx.exception.__cause__)

    def test_wrap_is_consistent_across_entry_points(self):
        """Same structured error from validate_psd, get_psd_info, _load_psd."""
        for call in (
            lambda: self.adapter.validate_psd(self._corrupt),
            lambda: self.adapter.get_psd_info(self._corrupt),
            lambda: self.adapter._load_psd(self._corrupt),
        ):
            with self.assertRaises(PsdParseError) as ctx:
                call()
            self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))

    def test_corrupt_psd_fails_through_orchestrator_without_manifest(self):
        """orchestrate must stop on corrupt input and write no manifest."""
        orchestrator = ScriptingContainer().orchestrator
        output = self._tmpdir / "out" / "manifest.json"
        with self.assertRaises(PsdParseError):
            orchestrator.orchestrate(
                PsdFilePathVO(value=self._corrupt),
                output_path=ManifestPathVO(value=str(output)),
            )
        self.assertFalse(output.exists())


class TestNegativePathDistinctFailures(unittest.TestCase):
    """Missing file and unsupported extension keep their distinct messages."""

    def setUp(self) -> None:
        self.adapter = AdapterPsdTools()

    def test_missing_file_keeps_file_not_found(self):
        """A missing file stays FileNotFoundError, not wrapped as corrupt."""
        with self.assertRaises(FileNotFoundError) as ctx:
            self.adapter.validate_psd("/nonexistent/artwork.psd")
        self.assertIn("PSD file not found", str(ctx.exception))
        self.assertNotIsInstance(ctx.exception, PsdParseError)

    def test_missing_file_keeps_file_not_found_in_get_psd_info(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            self.adapter.get_psd_info("/nonexistent/artwork.psd")
        self.assertIn("PSD file not found", str(ctx.exception))

    def test_psb_extension_keeps_unsupported_message(self):
        with (
            patch("os.path.isfile", return_value=True),
            self.assertRaises(ValueError) as ctx,
        ):
            self.adapter.validate_psd("drawing.psb")
        self.assertIn("Only .psd is supported", str(ctx.exception))
        self.assertNotIsInstance(ctx.exception, PsdParseError)

    def test_pdd_extension_keeps_unsupported_message(self):
        with (
            patch("os.path.isfile", return_value=True),
            self.assertRaises(ValueError) as ctx,
        ):
            self.adapter.validate_psd("drawing.pdd")
        self.assertIn("Only .psd is supported", str(ctx.exception))


class TestPsdObjectCacheBounded(unittest.TestCase):
    """_PSD_OBJECT_CACHE must not grow without bound."""

    def setUp(self) -> None:
        self._old_cache = _PSD_OBJECT_CACHE.copy()
        _PSD_OBJECT_CACHE.clear()
        self._old_max = _PSD_OBJECT_CACHE_MAX_SIZE

    def tearDown(self) -> None:
        _PSD_OBJECT_CACHE.clear()
        _PSD_OBJECT_CACHE.update(self._old_cache)
        # restore the module-level cap
        import modules.scripting.src.capabilities_psdtools_adapter as m

        m._PSD_OBJECT_CACHE_MAX_SIZE = self._old_max

    def test_cache_caps_at_max_size_with_fifo_eviction(self):
        """Cache must evict the oldest entry once it exceeds the cap.

        Uses copies of a real fixture (distinct paths, distinct mtimes) so the
        open actually succeeds and exercises the eviction path, not parse errors.
        """
        import tempfile

        import modules.scripting.src.capabilities_psdtools_adapter as m

        m._PSD_OBJECT_CACHE_MAX_SIZE = 4
        tmpdir = Path(tempfile.mkdtemp(prefix="psd-cache-"))

        from modules.scripting.src.capabilities_psdtools_adapter import (
            _cached_open_psd,
        )

        paths: list[str] = []
        src = _FIXTURE.read_bytes()
        for i in range(6):
            p = tmpdir / f"f{i}.psd"
            p.write_bytes(src)
            # Distribute mtimes one second apart so cache keys stay distinct.
            mtime = 1_000_000 + i
            os.utime(p, (mtime, mtime))
            paths.append(str(p))

        for p in paths:
            _cached_open_psd(p)
        self.assertLessEqual(len(_PSD_OBJECT_CACHE), 4)
        # FIFO eviction: the two oldest entries are gone.
        keys = [k[0] for k in _PSD_OBJECT_CACHE]
        self.assertNotIn(paths[0], keys)
        self.assertNotIn(paths[1], keys)
        self.assertIn(paths[5], keys)


if __name__ == "__main__":
    unittest.main()
