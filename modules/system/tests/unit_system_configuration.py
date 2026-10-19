"""Unit coverage for certified-spec locking and configuration discovery."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.system.taxonomy_system_constant import (
    CONFIG_SCHEMA_VERSION,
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
    monkeypatch.delenv("XDG_CONFIG_DIRS", raising=False)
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
    configuration = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    )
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


def test_xdg_config_dirs_system_fallback_is_discovered(monkeypatch, tmp_path):
    """XDG_CONFIG_DIRS serves as system-level configuration fallback."""
    _isolate(monkeypatch, tmp_path)
    sys_cfg = tmp_path / "sys-xdg"
    monkeypatch.setenv("XDG_CONFIG_DIRS", str(sys_cfg))
    _write_config(
        sys_cfg / "psd-timelapse" / "config.json",
        '{"preset": "slow"}',
    )
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "slow"


def test_xdg_config_home_wins_over_xdg_config_dirs(monkeypatch, tmp_path):
    """User-level XDG_CONFIG_HOME outranks system-level XDG_CONFIG_DIRS."""
    _isolate(monkeypatch, tmp_path)
    sys_cfg = tmp_path / "sys-xdg"
    monkeypatch.setenv("XDG_CONFIG_DIRS", str(sys_cfg))
    _write_config(
        sys_cfg / "psd-timelapse" / "config.json",
        '{"preset": "slow"}',
    )
    _write_config(
        tmp_path / "xdg-config" / "psd-timelapse" / "config.json",
        '{"preset": "faster"}',
    )
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "faster"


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


def test_environment_config_is_discovered(monkeypatch, tmp_path):
    """$PSD_TIMELAPSE_CONFIG is the one discovery rule all three entries share."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "from-env.json", '{"preset": "slower"}')
    monkeypatch.setenv("PSD_TIMELAPSE_CONFIG", str(path))
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "slower"


def test_environment_config_wins_over_discovered_files(monkeypatch, tmp_path):
    """An operator pointing at one file outranks whatever sits in the workspace."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / ".psdtimelapse" / "config.json", '{"preset": "faster"}')
    _write_config(
        tmp_path / "xdg-config" / "psd-timelapse" / "config.json",
        '{"preset": "veryslow"}',
    )
    path = _write_config(tmp_path / "from-env.json", '{"preset": "medium"}')
    monkeypatch.setenv("PSD_TIMELAPSE_CONFIG", str(path))
    config = CapabilitiesSystemConfiguration().load()
    assert config.preset.value == "medium"


def test_explicit_path_wins_over_environment_config(monkeypatch, tmp_path):
    """The caller-supplied path stays the highest priority source."""
    _isolate(monkeypatch, tmp_path)
    monkeypatch.setenv(
        "PSD_TIMELAPSE_CONFIG",
        str(_write_config(tmp_path / "from-env.json", '{"preset": "slower"}')),
    )
    path = _write_config(tmp_path / "explicit.json", '{"preset": "veryfast"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.preset.value == "veryfast"


def test_missing_environment_config_is_rejected(monkeypatch, tmp_path):
    """A config the operator named explicitly is never silently ignored."""
    _isolate(monkeypatch, tmp_path)
    monkeypatch.setenv("PSD_TIMELAPSE_CONFIG", str(tmp_path / "nope.json"))
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration().load()
    assert "nope.json" in str(error.value)
    assert "PSD_TIMELAPSE_CONFIG" in str(error.value)


def test_declared_schema_version_is_accepted(monkeypatch, tmp_path):
    """A current-version file loads and the version key is not an override."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json", '{"schema_version": 1, "preset": "slow"}'
    )
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.preset.value == "slow"


def test_config_without_schema_version_still_loads(monkeypatch, tmp_path):
    """Files written before the key existed are version 1, not invalid."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(tmp_path / "explicit.json", '{"preset": "medium"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(path))
    ).load()
    assert config.preset.value == "medium"


def test_future_schema_version_is_rejected_with_the_supported_one(
    monkeypatch, tmp_path
):
    """A newer file must say which version this build reads, not list unknown keys."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json",
        '{"schema_version": 2, "encoder_preset": "slow"}',
    )
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    message = str(error.value)
    assert "schema" in message
    assert "2" in message
    assert str(CONFIG_SCHEMA_VERSION) in message
    assert "encoder_preset" not in message


@pytest.mark.parametrize("declared", ['"1"', "true", "null", "1.5"])
def test_non_integer_schema_version_is_rejected(monkeypatch, tmp_path, declared):
    """A version that is not an integer cannot be migrated, so it fails early."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json", f'{{"schema_version": {declared}}}'
    )
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "schema_version" in str(error.value)


def test_schema_version_is_validated_before_the_override_check(monkeypatch, tmp_path):
    """An unreadable schema is the actionable fault, not the keys inside it."""
    _isolate(monkeypatch, tmp_path)
    path = _write_config(
        tmp_path / "explicit.json", '{"schema_version": 9, "bitrate": 4000}'
    )
    with pytest.raises(ConfigurationError) as error:
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(path))).load()
    assert "bitrate" not in str(error.value)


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
        CapabilitiesSystemConfiguration(config_path=FilePath(value=str(missing))).load()
    assert "nope.json" in str(error.value)


def test_relative_explicit_config_resolves_against_cwd(monkeypatch, tmp_path):
    """A relative --config path keeps working from the project directory."""
    _isolate(monkeypatch, tmp_path)
    _write_config(tmp_path / "local.json", '{"preset": "slower"}')
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value="local.json")
    ).load()
    assert config.preset.value == "slower"
