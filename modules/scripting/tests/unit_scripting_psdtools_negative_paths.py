"""Negative-path contract tests for CapabilitiesPsdToolsAdapter PSD input handling.

Guards (QA P0 t_4f4b12fb / qwen F-5):
- A corrupt .psd must surface a structured, actionable error (PsdParseError)
  with the raw psd-tools cause chained on ``__cause__`` — not a bare library
  ValueError like '8307 is not a valid ColorMode'.
- The wrapping must be consistent across validate_psd / get_psd_info /
  _load_psd (same raw-leak class).
- Distinct failure classes must keep their distinct messages:
  missing file -> FileNotFoundError, unsupported extension (.psb/.pdd) ->
  ValueError, corrupt/truncated/zero-byte -> PsdParseError, valid document with
  zero layers -> ValueError from the orchestrator ("no usable layers").
- A corrupt input must never leave a manifest behind (orchestrate stops
  before any write).
- The adapter's parsed-PSD cache is instance-scoped and stays bounded
  (FIFO cap); a fresh adapter never sees another adapter's documents.

The corrupt and zero-layer inputs are the committed fixtures
``fixtures/corrupt.psd`` (truncated header) and ``fixtures/empty.psd`` (valid
header, zero layers), so the invalid-input paths exercise the real parser
(QA SCRIPT-01, plan item 5.4).
"""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
    PsdParseError,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO

_FIXTURES_DIR = Path(__file__).resolve().parents[3] / "fixtures"
_FIXTURE = _FIXTURES_DIR / "sycan-front-shirt.psd"
_CORRUPT_FIXTURE = _FIXTURES_DIR / "corrupt.psd"
_EMPTY_FIXTURE = _FIXTURES_DIR / "empty.psd"


class TestNegativePathCorruptInput(unittest.TestCase):
    """Corrupt/truncated/zero-layer .psd must raise a structured, actionable error."""

    def setUp(self) -> None:
        # Each test builds its own adapter, and the parsed-PSD cache lives on
        # the instance, so capacity assertions start from an empty cache.
        self.adapter = CapabilitiesPsdToolsAdapter()
        self._tmpdir = Path(self._make_tmpdir())
        self._garbage = self._write(
            "garbage.psd", b"\x00\x01\x02" + os.urandom(512) + b"\xff\xfe"
        )
        self._corrupt = str(_CORRUPT_FIXTURE)
        self._empty = self._write("zero-byte.psd", b"")
        self._no_layers = str(_EMPTY_FIXTURE)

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
            self.adapter.validate_psd(self._garbage)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIn(self._garbage, str(ctx.exception))
        # raw psd-tools parser error must be chained as the cause
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_truncated_header_fixture_raises_structured_error(self):
        """fixtures/corrupt.psd: a real truncated header, not a mock."""
        with self.assertRaises(PsdParseError) as ctx:
            self.adapter.validate_psd(self._corrupt)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIsNotNone(ctx.exception.__cause__)

    def test_zero_byte_psd_raises_structured_error(self):
        with self.assertRaises(PsdParseError) as ctx:
            self.adapter.validate_psd(self._empty)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIsNotNone(ctx.exception.__cause__)

    def test_zero_layer_fixture_opens_but_reports_no_layers(self):
        """fixtures/empty.psd parses: it is a valid document with nothing in it."""
        self.adapter.validate_psd(self._no_layers)
        info = self.adapter.get_psd_info(self._no_layers)
        self.assertFalse(info.has_layers)
        self.assertEqual(info.layer_count, 0)
        self.assertEqual(self.adapter.load_psd_for_input(self._no_layers), [])

    def test_zero_layer_fixture_is_rejected_by_the_orchestrator(self):
        """A valid zero-layer PSD fails FR-SCRIPTING-001, not the corrupt-input path."""
        orchestrator = ScriptingContainer().orchestrator
        with self.assertRaises(ValueError) as ctx:
            orchestrator.validate_psd(PsdFilePathVO(value=self._no_layers))
        self.assertNotIsInstance(ctx.exception, PsdParseError)
        self.assertIn("no usable layers", str(ctx.exception))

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

    def test_runtime_error_from_open_surfaces_as_psd_parse_error(self):
        """A RuntimeError raised by PSDImage.open must surface as PsdParseError."""

        def _raise_corrupt(_path: object) -> None:
            raise RuntimeError("corrupt document")

        with (
            patch("psd_tools.PSDImage.open", side_effect=_raise_corrupt),
            self.assertRaises(PsdParseError) as ctx,
        ):
            self.adapter._load_psd(self._corrupt)
        self.assertIn("Invalid or corrupt PSD input", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)
        self.assertEqual(str(ctx.exception.__cause__), "corrupt document")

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
        self.adapter = CapabilitiesPsdToolsAdapter()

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
    """The adapter's parsed-PSD cache must stay bounded."""

    def setUp(self) -> None:
        self.adapter = CapabilitiesPsdToolsAdapter()

    def _copies_of_fixture(self, count: int) -> list[str]:
        """Write `count` copies of the real fixture with distinct mtimes."""
        import tempfile

        tmpdir = Path(tempfile.mkdtemp(prefix="psd-cache-"))
        src = _FIXTURE.read_bytes()
        paths: list[str] = []
        for index in range(count):
            path = tmpdir / f"f{index}.psd"
            path.write_bytes(src)
            # Distribute mtimes one second apart so cache keys stay distinct.
            mtime = 1_000_000 + index
            os.utime(path, (mtime, mtime))
            paths.append(str(path))
        return paths

    def test_cache_caps_at_max_size_with_fifo_eviction(self):
        """Cache must evict the oldest entry once it exceeds the cap.

        Uses copies of a real fixture (distinct paths, distinct mtimes) so the
        open actually succeeds and exercises the eviction path, not parse errors.
        """
        self.adapter._psd_object_cache_max_size = 4
        paths = self._copies_of_fixture(6)

        for path in paths:
            self.adapter._cached_open_psd(path)
        keys = [key[0] for key in self.adapter._psd_objects]
        self.assertLessEqual(len(self.adapter._psd_objects), 4)
        self.assertNotIn(paths[0], keys)
        self.assertNotIn(paths[1], keys)
        self.assertIn(paths[5], keys)

    def test_a_second_adapter_starts_with_an_empty_cache(self):
        """Instance scope: one adapter cannot serve another's parsed document."""
        paths = self._copies_of_fixture(1)
        opened = self.adapter._cached_open_psd(paths[0])
        self.assertEqual(len(self.adapter._psd_objects), 1)
        self.assertEqual(len(CapabilitiesPsdToolsAdapter()._psd_objects), 0)
        self.assertIs(self.adapter._cached_open_psd(paths[0]), opened)


if __name__ == "__main__":
    unittest.main()
