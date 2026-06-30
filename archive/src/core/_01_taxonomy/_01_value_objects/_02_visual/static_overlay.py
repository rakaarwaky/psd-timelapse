from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class StaticHUD:
    elements: list = field(default_factory=list)
    visible: bool = True


@dataclass(frozen=True)
class HUDComponent:
    overlay: Any
    static_hud: Any
    frame_index: int
    progress_percent: float


@dataclass(frozen=True)
class VisualOverlay:
    pass
