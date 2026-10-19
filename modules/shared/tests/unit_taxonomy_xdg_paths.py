"""Unit tests for XDG path resolution (taxonomy) and directory provisioning (utility)."""

import os
import stat
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_filesystem import (
    ensure_base_dirs,
    ensure_runtime_dir,
    manifest_timestamp,
)

# The five Base Directory variables this app resolves (runtime has no fallback).
BASE_DIR_ENV = (
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "XDG_CACHE_HOME",
    "XDG_STATE_HOME",
    "XDG_RUNTIME_DIR",
    "XDG_CONFIG_DIRS",
    "XDG_DATA_DIRS",
)


def _clean_xdg_env(home: Path) -> dict[str, str]:
    """Return an environment where no XDG_* override is set."""
    env = {key: value for key, value in os.environ.items() if key not in BASE_DIR_ENV}
    env["HOME"] = str(home)
    return env


class TestManifestTimestamp(unittest.TestCase):
    """Test case for the shared legacy manifest timestamp helper."""

    def test_manifest_timestamp_format(self):
        """Manifest timestamps use the 15-char YYYYMMDD_HHMMSS shape."""
        value = manifest_timestamp()
        self.assertEqual(len(value), 15)
        self.assertEqual(value[8], "_")


class TestRuntimeDirSpecContract(unittest.TestCase):
    """XDG_RUNTIME_DIR has no fallback: unset must yield None, never $HOME."""

    def test_runtime_dir_unset_returns_none(self):
        """Unset XDG_RUNTIME_DIR returns None instead of a $HOME path."""
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            with patch.dict(os.environ, _clean_xdg_env(home), clear=True):
                self.assertIsNone(XDGPaths.runtime_dir())
                self.assertIsNone(ensure_runtime_dir())
            self.assertEqual(
                sorted(p.name for p in home.iterdir()),
                [],
                "runtime_dir must never create anything under $HOME",
            )

    def test_runtime_dir_empty_returns_none(self):
        """An empty XDG_RUNTIME_DIR value is treated as unset."""
        with patch.dict(os.environ, {"XDG_RUNTIME_DIR": ""}, clear=True):
            self.assertIsNone(XDGPaths.runtime_dir())

    def test_runtime_dir_set_and_created_private(self):
        """When set, ensure_runtime_dir() creates the app dir with mode 0700."""
        with TemporaryDirectory() as tmp:
            runtime_root = Path(tmp) / "run"
            with patch.dict(
                os.environ, {"XDG_RUNTIME_DIR": str(runtime_root)}, clear=True
            ):
                self.assertEqual(XDGPaths.runtime_dir(), runtime_root / "psd-timelapse")
                created = ensure_runtime_dir()
            self.assertIsNotNone(created)
            assert created is not None
            self.assertTrue(created.is_dir())
            mode = stat.S_IMODE(created.stat().st_mode)
            self.assertEqual(mode, 0o700)

    def test_runtime_dir_pre_existing_world_readable_is_tightened(self):
        """A pre-existing 0755 app dir is tightened to 0700, not returned as-is.

        Path.mkdir(mode=...) is a no-op for permissions when the directory
        already exists; ensure_runtime_dir() must chmod explicitly so the
        XDG privacy contract (0700) holds even for inherited directories.
        """
        with TemporaryDirectory() as tmp:
            runtime_root = Path(tmp) / "run"
            app_dir = runtime_root / "psd-timelapse"
            app_dir.mkdir(mode=0o755, parents=True)
            self.assertEqual(stat.S_IMODE(app_dir.stat().st_mode), 0o755)
            with patch.dict(
                os.environ, {"XDG_RUNTIME_DIR": str(runtime_root)}, clear=True
            ):
                returned = ensure_runtime_dir()
            self.assertEqual(returned, app_dir)
            mode = stat.S_IMODE(app_dir.stat().st_mode)
            self.assertEqual(
                mode, 0o700, "pre-existing world-readable runtime dir must be 0700"
            )


class TestNoNonSpecEnvReads(unittest.TestCase):
    """The non-spec user-dir variable must not drive any default output."""

    def test_source_never_reads_a_videos_env_var(self):
        """No os.environ lookup for a VIDEOS variable exists in the module."""
        import modules.shared.src.common.taxonomy_xdg_paths_vo as xdg_module

        source = Path(xdg_module.__file__).read_text(encoding="utf-8")
        for line in source.splitlines():
            if "environ" in line:
                self.assertNotIn("VIDEO", line.upper())
        self.assertFalse(hasattr(XDGPaths, "videos_dir"))


class TestEnsureDirsScope(unittest.TestCase):
    """ensure_base_dirs() creates exactly config/data/cache/state and nothing else."""

    def test_creates_exactly_four_base_dirs(self):
        """Only the four fallback-capable base dirs are created under $HOME."""
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            with patch.dict(os.environ, _clean_xdg_env(home), clear=True):
                ensure_base_dirs()
            created = sorted(
                str(path.relative_to(home)) for path in home.rglob("*") if path.is_dir()
            )
            self.assertEqual(
                created,
                sorted(
                    [
                        ".cache",
                        ".cache/psd-timelapse",
                        ".config",
                        ".config/psd-timelapse",
                        ".local",
                        ".local/share",
                        ".local/share/psd-timelapse",
                        ".local/state",
                        ".local/state/psd-timelapse",
                    ]
                ),
            )
            self.assertFalse((home / ".local/run").exists())
            self.assertFalse((home / "Videos").exists())

    def test_creates_base_dirs_private_0700(self):
        """The four base dirs are created with mode 0700 for privacy."""
        old_umask = os.umask(0o022)
        try:
            with TemporaryDirectory() as tmp:
                home = Path(tmp)
                with patch.dict(os.environ, _clean_xdg_env(home), clear=True):
                    ensure_base_dirs()
                    for path in (
                        XDGPaths.config_dir(),
                        XDGPaths.data_dir(),
                        XDGPaths.cache_dir(),
                        XDGPaths.state_dir(),
                    ):
                        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
        finally:
            os.umask(old_umask)

    def test_taxonomy_path_module_writes_nothing(self) -> None:
        """XDG resolution stays side-effect free: provisioning left taxonomy."""
        import modules.shared.src.common.taxonomy_xdg_paths_vo as xdg_module

        source = Path(xdg_module.__file__).read_text(encoding="utf-8")
        for line in source.splitlines():
            code = line.split("#", 1)[0]
            for call in (".mkdir(", "os.chmod(", "os.remove(", "open("):
                self.assertNotIn(call, code, f"taxonomy performs I/O: {code.strip()}")
        self.assertFalse(hasattr(XDGPaths, "ensure_dirs"))
        self.assertFalse(hasattr(XDGPaths, "ensure_runtime_dir"))


class TestXdgEnvIsolation(unittest.TestCase):
    """Every path follows its XDG_* variable when the environment sets one."""

    def test_all_paths_follow_env_overrides(self):
        """Patched HOME + XDG_* env vars redirect every resolved path."""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {
                "HOME": str(root / "home"),
                "XDG_CONFIG_HOME": str(root / "cfg"),
                "XDG_DATA_HOME": str(root / "data"),
                "XDG_CACHE_HOME": str(root / "cache"),
                "XDG_STATE_HOME": str(root / "state"),
                "XDG_RUNTIME_DIR": str(root / "run"),
            }
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(XDGPaths.config_dir(), root / "cfg/psd-timelapse")
                self.assertEqual(XDGPaths.data_dir(), root / "data/psd-timelapse")
                self.assertEqual(XDGPaths.venv_dir(), root / "data/psd-timelapse/venv")
                self.assertEqual(
                    XDGPaths.manifest_dir(), root / "data/psd-timelapse/manifest"
                )
                self.assertEqual(XDGPaths.cache_dir(), root / "cache/psd-timelapse")
                self.assertEqual(XDGPaths.state_dir(), root / "state/psd-timelapse")
                self.assertEqual(XDGPaths.runtime_dir(), root / "run/psd-timelapse")
                self.assertEqual(
                    XDGPaths.psd_output_dir(
                        "sycan-pants", timestamp="2026-08-29_10h51m06s"
                    ),
                    root / "data/psd-timelapse/sycan-pants-2026-08-29_10h51m06s",
                )
                ensure_base_dirs()
            self.assertFalse((root / "home").exists())

    def test_relative_env_values_fall_back_to_home(self):
        """Per the spec, relative XDG values are invalid and are ignored."""
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = _clean_xdg_env(home)
            env["XDG_DATA_HOME"] = "relative-data"
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(
                    XDGPaths.data_dir(), home / ".local/share/psd-timelapse"
                )
            with patch.dict(
                os.environ, {"XDG_RUNTIME_DIR": "relative-run"}, clear=True
            ):
                self.assertIsNone(XDGPaths.runtime_dir())

    def test_whitespace_env_values_fall_back_to_home(self):
        """Whitespace-only XDG values are treated as empty and fall back."""
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = _clean_xdg_env(home)
            env["XDG_DATA_HOME"] = "   "
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(
                    XDGPaths.data_dir(), home / ".local/share/psd-timelapse"
                )

    def test_system_dirs_defaults_and_overrides(self):
        """System search directories follow defaults or colon-separated env values."""
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                XDGPaths.config_dirs(),
                (Path("/etc/xdg/psd-timelapse"),),
            )
            self.assertEqual(
                XDGPaths.data_dirs(),
                (
                    Path("/usr/local/share/psd-timelapse"),
                    Path("/usr/share/psd-timelapse"),
                ),
            )
            with patch.dict(
                os.environ,
                {
                    "XDG_CONFIG_DIRS": "/custom/etc/xdg:/opt/xdg",
                    "XDG_DATA_DIRS": "/opt/share:relative/share:/custom/share",
                },
                clear=True,
            ):
                self.assertEqual(
                    XDGPaths.config_dirs(),
                    (
                        Path("/custom/etc/xdg/psd-timelapse"),
                        Path("/opt/xdg/psd-timelapse"),
                    ),
                )
                # relative entry "relative/share" is ignored per spec
                self.assertEqual(
                    XDGPaths.data_dirs(),
                    (
                        Path("/opt/share/psd-timelapse"),
                        Path("/custom/share/psd-timelapse"),
                    ),
                )


class TestTaxonomyXdgPaths(unittest.TestCase):
    """Test case for verifying XDG standard paths and timestamped naming."""

    def test_psd_output_dir_layout(self):
        """Per-PSD output root lives directly under the XDG data dir with timestamp."""
        psd_dir = XDGPaths.psd_output_dir(
            "sycan-pants", timestamp="2026-08-29_10h51m06s"
        )
        self.assertEqual(
            psd_dir,
            XDGPaths.data_dir() / "sycan-pants-2026-08-29_10h51m06s",
        )
        self.assertTrue(psd_dir.name.startswith("sycan-pants-"))

    def test_psd_output_dir_default_timestamp(self):
        """Per-PSD output root generates a timestamp when omitted."""
        psd_dir = XDGPaths.psd_output_dir("sycan-pants")
        self.assertTrue(psd_dir.name.startswith("sycan-pants-"))
        self.assertEqual(psd_dir.parent, XDGPaths.data_dir())

    def test_default_dirs_follow_home_fallback(self):
        """With no XDG_* set, base dirs fall back to the documented $HOME paths."""
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            with patch.dict(os.environ, _clean_xdg_env(home), clear=True):
                self.assertEqual(XDGPaths.config_dir(), home / ".config/psd-timelapse")
                self.assertEqual(
                    XDGPaths.data_dir(), home / ".local/share/psd-timelapse"
                )
                self.assertEqual(XDGPaths.cache_dir(), home / ".cache/psd-timelapse")
                self.assertEqual(
                    XDGPaths.state_dir(), home / ".local/state/psd-timelapse"
                )


if __name__ == "__main__":
    unittest.main()
