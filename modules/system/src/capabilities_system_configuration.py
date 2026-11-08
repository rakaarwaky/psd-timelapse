"""Local configuration capability for the P0 render controller."""

import json
import os
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FRAME_RATE,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
)
from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameRate,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.system.contract_system_services_protocol import (
    ISystemConfigurationProtocol,
)
from modules.shared.src.system.taxonomy_system_constant import (
    CONFIG_ENV_VAR,
    CONFIG_FILE_NAME,
    CONFIG_SCHEMA_KEY,
    CONFIG_SCHEMA_VERSION,
    DEFAULT_CODEC,
    DEFAULT_CRF,
    DEFAULT_PIXEL_FORMAT,
    DEFAULT_PRESET,
    LOCKED_CONFIG_FIELDS,
    LOCKED_CONFIG_REASON,
    OVERRIDABLE_CONFIG_FIELDS,
    WORKSPACE_DIR_NAME,
)
from modules.shared.src.system.taxonomy_system_vo import (
    CodecVO,
    CrfVO,
    PixelDimension,
    PixelFormatVO,
    PresetVO,
    SystemConfigVO,
)


# ─── Block 1: Module Declaration ────────────────────────────────────────────────────
class CapabilitiesSystemConfiguration(ISystemConfigurationProtocol):
    """Load typed local configuration from certified defaults and JSON overrides."""

    def __init__(self, config_path: FilePath | None = None) -> None:
        self._config_path = config_path

    # ─── Block 2: Module Contract ───────────────────────────────────────────────────────────────
    def load(self) -> SystemConfigVO:
        """Return validated defaults merged with supported local overrides."""
        path = self._resolve_path()
        values = self._read_values(path)
        values = self._check_schema_version(values, path)
        self._validate_overrides(values, path)
        return self._build_config(values)

    # ─── Block 3: Module Helpers ───────────────────────────────────────────────────
    def _resolve_path(self) -> Path | None:
        """Return the explicit config file, the environment file, or a discovered candidate.

        An explicit path or a path named by $PSD_TIMELAPSE_CONFIG that does not
        exist is an error: the caller asked for a specific file and rendering
        with defaults instead would hide the mistake. Discovered candidates are
        optional, so a missing one means pure defaults.
        """
        if self._config_path is not None:
            explicit = Path(self._config_path.value).expanduser()
            if not explicit.is_file():
                raise ConfigurationError(f"Configuration file not found: {explicit}")
            return explicit
        configured = os.environ.get(CONFIG_ENV_VAR, "").strip()
        if configured:
            from_environment = Path(configured).expanduser()
            if not from_environment.is_file():
                raise ConfigurationError(
                    f"Configuration file not found: {from_environment} "
                    f"(from {CONFIG_ENV_VAR})"
                )
            return from_environment
        candidates = [
            Path.cwd() / WORKSPACE_DIR_NAME / CONFIG_FILE_NAME,
            XDGPaths.config_dir() / CONFIG_FILE_NAME,
        ]
        for sys_config_dir in XDGPaths.config_dirs():
            candidates.append(sys_config_dir / CONFIG_FILE_NAME)
        return next(
            (candidate for candidate in candidates if candidate.is_file()), None
        )

    @staticmethod
    def _check_schema_version(
        values: dict[str, object], source: Path | None
    ) -> dict[str, object]:
        """Validate the declared config schema and return the overridable keys.

        The key is optional: a file written before it existed carries no version
        and is read as version 1. A version this build cannot read fails here,
        before any key is interpreted, so a renamed setting is reported as a
        schema mismatch instead of an unknown key.
        """
        if CONFIG_SCHEMA_KEY not in values:
            return values
        declared = values[CONFIG_SCHEMA_KEY]
        origin = str(source) if source is not None else "configuration"
        if isinstance(declared, bool) or not isinstance(declared, int):
            raise ConfigurationError(
                f"{CONFIG_SCHEMA_KEY} in {origin} must be the integer "
                f"{CONFIG_SCHEMA_VERSION}, got {declared!r}"
            )
        if declared != CONFIG_SCHEMA_VERSION:
            raise ConfigurationError(
                f"Unsupported config schema {declared} in {origin}; this build "
                f"reads {CONFIG_SCHEMA_VERSION}. Update the file to schema "
                f"{CONFIG_SCHEMA_VERSION} or run a build that supports {declared}"
            )
        return {key: value for key, value in values.items() if key != CONFIG_SCHEMA_KEY}

    @staticmethod
    def _read_values(path: Path | None) -> dict[str, object]:
        """Decode the JSON object held by the resolved configuration file."""
        if path is None:
            return {}
        with path.open("r", encoding="utf-8") as handle:
            try:
                decoded = json.load(handle)
            except json.JSONDecodeError as error:
                raise ConfigurationError(
                    f"Invalid JSON in {path}: {error.msg} "
                    f"(line {error.lineno}, column {error.colno})"
                ) from error
        if not isinstance(decoded, dict):
            raise ConfigurationError(
                f"System configuration must be a JSON object: {path}"
            )
        return {str(key): value for key, value in decoded.items()}

    @staticmethod
    def _validate_overrides(values: dict[str, object], source: Path | None) -> None:
        """Reject locked output-spec keys and keys no consumer would apply."""
        if not values:
            return
        origin = str(source) if source is not None else "configuration"
        keys = set(values)
        locked = sorted(keys & set(LOCKED_CONFIG_FIELDS))
        if locked:
            names = ", ".join(locked)
            raise ConfigurationError(
                f"{names} in {origin} belongs to the {LOCKED_CONFIG_REASON} and "
                f"cannot be configured; remove {names}"
            )
        unknown = sorted(keys - set(OVERRIDABLE_CONFIG_FIELDS))
        if unknown:
            raise ConfigurationError(
                f"Unknown configuration keys in {origin}: {', '.join(unknown)}; "
                f"supported keys: {', '.join(sorted(OVERRIDABLE_CONFIG_FIELDS))}"
            )

    @staticmethod
    def _build_config(values: dict[str, object]) -> SystemConfigVO:
        """Build typed configuration, keeping certified output fields constant."""
        cls = CapabilitiesSystemConfiguration
        data_dir = str(XDGPaths.data_dir())
        return SystemConfigVO(
            output_size=PixelDimension(width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT),
            frame_rate=FrameRate(fps=DEFAULT_FRAME_RATE),
            codec=CodecVO(value=DEFAULT_CODEC),
            crf=CrfVO(value=DEFAULT_CRF),
            preset=PresetVO(
                value=cls._string_value(values.get("preset", DEFAULT_PRESET), "preset")
            ),
            pixel_format=PixelFormatVO(value=DEFAULT_PIXEL_FORMAT),
            output_dir=FilePath(
                value=cls._string_value(
                    values.get("output_dir", data_dir), "output_dir"
                )
            ),
            workspace_dir=FilePath(
                value=cls._string_value(
                    values.get("workspace_dir", data_dir), "workspace_dir"
                )
            ),
            cleanup_on_failure=cls._bool_value(
                values.get("cleanup_on_failure", True), "cleanup_on_failure"
            ),
        )

    @staticmethod
    def _string_value(value: object, name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ConfigurationError(f"{name} must be a non-empty string")
        return value

    @staticmethod
    def _bool_value(value: object, name: str) -> bool:
        if not isinstance(value, bool):
            raise ConfigurationError(f"{name} must be true or false")
        return value


__all__ = ["CapabilitiesSystemConfiguration"]
