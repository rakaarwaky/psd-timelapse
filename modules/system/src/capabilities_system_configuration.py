"""Local configuration capability for the P0 render controller."""

import json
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
    SystemConfigurationProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    CodecVO,
    CrfVO,
    PixelDimension,
    PixelFormatVO,
    PresetVO,
    SystemConfigVO,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSystemConfiguration(SystemConfigurationProtocol):
    """Load typed local configuration from defaults and an optional JSON file."""

    def __init__(self, config_path: FilePath | None = None) -> None:
        self._config_path = config_path

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def load(self) -> SystemConfigVO:
        """Return validated defaults merged with supported local overrides."""
        values: dict[str, object] = {}
        if self._config_path is not None:
            path = Path(self._config_path.value).expanduser()
            if path.exists():
                with path.open("r", encoding="utf-8") as handle:
                    decoded = json.load(handle)
                if not isinstance(decoded, dict):
                    raise ConfigurationError(
                        "System configuration must be a JSON object"
                    )
                values = decoded
        return self._build_config(values)

    def reload(self) -> SystemConfigVO:
        """Re-read configuration from the configured path."""
        return self.load()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _build_config(values: dict[str, object]) -> SystemConfigVO:
        """Build a typed configuration from validated primitive input data."""
        cls = CapabilitiesSystemConfiguration
        width = cls._positive_int(values.get("width", DEFAULT_WIDTH), "width")
        height = cls._positive_int(values.get("height", DEFAULT_HEIGHT), "height")
        fps = cls._positive_float(values.get("fps", DEFAULT_FRAME_RATE), "fps")
        crf = cls._non_negative_int(values.get("crf", 18), "crf")
        return SystemConfigVO(
            output_size=PixelDimension(width=width, height=height),
            frame_rate=FrameRate(fps=fps),
            codec=CodecVO(value=cls._string_value(values.get("codec", "libx264"), "codec")),
            crf=CrfVO(value=crf),
            preset=PresetVO(
                value=cls._string_value(values.get("preset", "veryfast"), "preset")
            ),
            pixel_format=PixelFormatVO(
                value=cls._string_value(
                    values.get("pixel_format", "yuv420p"), "pixel_format"
                )
            ),
            output_dir=FilePath(
                value=cls._string_value(
                    values.get("output_dir", str(XDGPaths.data_dir())), "output_dir"
                )
            ),
            workspace_dir=FilePath(
                value=cls._string_value(
                    values.get("workspace_dir", str(XDGPaths.data_dir())),
                    "workspace_dir",
                )
            ),
            cleanup_on_failure=bool(values.get("cleanup_on_failure", True)),
        )

    @staticmethod
    def _string_value(value: object, name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
        return value

    @staticmethod
    def _positive_int(value: object, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
        return value

    @staticmethod
    def _positive_float(value: object, name: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"{name} must be a positive number")
        return float(value)

    @staticmethod
    def _non_negative_int(value: object, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
        return value


__all__ = ["CapabilitiesSystemConfiguration"]
