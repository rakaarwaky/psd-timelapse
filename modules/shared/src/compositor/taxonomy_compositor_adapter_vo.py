"""Value objects for adapter metadata and UI colors (moved from infrastructure)."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AdapterInfo:
    """Metadata describing an adapter."""
    name: str = ""
    version: str = ""
    library_name: str = ""
    library_version: str = ""
    capabilities: tuple[str, ...] = ()


class PSColors:
    """Photoshop-like UI color constants."""
    PANEL = (40, 40, 40)
    BORDER = (60, 60, 60)
    LAYER_TAB = (50, 50, 50)
    TEXT = (200, 200, 200)
    MUTED = (120, 120, 120)
    SELECTED = (70, 130, 200)
    DIVIDER = (55, 55, 55)
