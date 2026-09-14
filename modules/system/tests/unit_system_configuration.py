"""Unit coverage for certified-spec locking and configuration discovery."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.system.taxonomy_system_constant import (
    LOCKED_CONFIG_FIELDS,
    OVERRIDABLE_CONFIG_FIELDS,
)
from modules.system.src.capabilities_system_configuration import (
    CapabilitiesSystemConfiguration,
)

_LOCKED_VALUES: dict[str, object] = {
    "width": 640,
    "height": 480,
    "fps": 24,
    "crf": 20,
    "codec": "libx265",
    "pixel_format": "yuv444p",
}


def _isolate(monkeypatch, tmp_path: Path) -> Path:
    """Pin CWD, XDG config, and XDG data to empty temp locations."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg-config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    return tmp_path


def _write_config(path: Path, payload: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")
    return path


def test_certified_defaults_apply_without_any_config_file(monkeypatch, tmp_path):
    """Zero configuration still produces the PRD-certified output spec."""
    _isolate(monkeypatch, tmp_path)
    config = CapabilitiesSystemConfiguration().load()
    assert config.output_size.width == 1080
    assert config.output_size.height == 1920
    assert config.frame_rate.fps == 30.0
    assert config.crf.value == 18
    assert config.codec.value == "libx264"
    assert config.pixel_format.value == "yuv420p"
    assert config.output_dir.value == str(tmp_path / "xdg-data" / "psd-timelapse")
    assert config.preset.value == "veryfast"
    assert config.cleanup_on_failure is True


@pytest.mark.parametrize("field", sorted(LOCKED_CONFIG_FIELDS))
def test_locked_output_spec_fields_are_rejected(monkeypatch, tmp_path, field):
    """A config file cannot move any certified output-spec field."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json", json.dumps({field: _LOCKED_VALUES[field]})
    )
    configuration = CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path)))
    with pytest.raises(ConfigurationError) as error:
        configuration.load()
    assert field in str(error.value)
    assert "PRD.md" in str(error.value)


def test_locked_field_is_rejected_from_discovered_config(monkeypatch, tmp_path):
    """Discovery does not weaken the locked-field guard."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / ".psdtimelapse" / "config.json", '{"fps": 24}')
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration().load()
    assert "fps" in str(error.value)


def test_preset_override_still_applies(monkeypatch, tmp_path):
    """Preset is an encoder-speed knob, so it stays configurable."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '{"preset": "slow"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.preset.value == "slow"
    assert config.output_size.width == 1080


def test_workspace_and_cleanup_overrides_still_apply(monkeypatch, tmp_path):
    """Paths and cleanup policy remain ordinary settings."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json",
        '{"output_dir": "/out", "workspace_dir": "/ws", "cleanup_on_failure": false}',
    )
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.output_dir.value == "/out"
    assert config.workspace_dir.value == "/ws"
    assert config.cleanup_on_failure is False


def test_cleanup_on_failure_must_be_boolean(monkeypatch, tmp_path):
    """A stringy truth value is rejected instead of silently read as True."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '{"cleanup_on_failure": "false"}')
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "cleanup_on_failure" in str(error.value)


def test_workspace_config_is_discovered(monkeypatch, tmp_path):
    """A .psdtimelapse/config.json next to the project loads with no flag."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / ".psdtimelapse" / "config.json", '{"preset": "medium"}')
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "medium"


def test_xdg_config_is_discovered(monkeypatch, tmp_path):
    """The XDG config home is the fallback discovery location."""
    _isolate(monkeypatch, tmp_path)
    _write_config(
        tmp_path / "xdg-config" / "psd-timelapse" / "config.json",
        '{"preset": "veryslow"}',
    )
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "veryslow"


def test_workspace_config_wins_over_xdg_config(monkeypatch, tmp_path):
    """Project-local configuration outranks the user-level file."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / ".psdtimelapse" / "config.json", '{"preset": "faster"}')
    _write_config(
        tmp_path / "xdg-config" / "psd-timelapse" / "config.json",
        '{"preset": "slower"}',
    )
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "faster"


def test_explicit_path_wins_over_discovery(monkeypatch, tmp_path):
    """An explicit --config-equivalent path suppresses discovered files."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / ".psdtimelapse" / "config.json", '{"preset": "faster"}')
    path = _write_config(tmp_path / "explicit.json", '{"preset": "veryfast"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.preset.value == "veryfast"


def test_unknown_config_key_is_rejected(monkeypatch, tmp_path):
    """Typo keys fail loudly because a silently ignored setting is a lie."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '{"bitrate": 4000}')
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "bitrate" in str(error.value)
    for key in sorted(OVERRIDABLE_CONFIG_FIELDS):
        assert key in str(error.value)


def test_malformed_json_names_the_offending_file(monkeypatch, tmp_path):
    """A syntax error is reported against the file the user pointed at."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '{"preset": "slow",}')
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "explicit.json" in str(error.value)


def test_non_object_json_is_rejected(monkeypatch, tmp_path):
    """A JSON array cannot describe configuration."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '["preset"]')
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "JSON object" in str(error.value)


def test_missing_explicit_config_is_rejected(monkeypatch, tmp_path):
    """Pointing at a file that is not there must not render with defaults."""
    _isolate(monkeypatch, tmp_path)
    missing = tmp_path / "nope.json"
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(
            config_path=FilePath(value=str(missing))
        ).load()
    assert "nope.json" in str(error.value)


def test_relative_explicit_config_resolves_against_cwd(monkeypatch, tmp_path):
    """A relative --config path keeps working from the project directory."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / "local.json", '{"preset": "slower"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value="local.json")
    ).load()
    assert config.preset.value == "slower"
