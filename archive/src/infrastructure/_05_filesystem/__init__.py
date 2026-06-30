"""
Module: _05_filesystem/protocols/__init__.py

Tujuan:
    Kumpulan protokol internal untuk modul filesystem.

Masalah:
    Definisi kontrak yang bersih di tingkat sub-modul.

Solusi:
    Eksport protokol internal filesystem.
"""

# Animator protocols
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)

# Compositor protocols - PSD callbacks
from src.core._02_capabilities._03_compositor._09_compose.psd_callbacks import (
    BrushToolFactoryProtocol,
    ImageProcessorProtocol,
    PathGeneratorProtocol,
)

# Compositor protocols - callbacks
from src.core._02_capabilities._03_compositor._09_compose.render_callbacks import (
    BrushCursorPosFn,
    DrawCursorUIFn,
    RevealMaskFn,
)

# Storage provider protocols
from src.infrastructure._05_filesystem.providers.protocols import (
    CanvasStateProtocol,
    IStorageProvider,
    MaskGeneratorProtocol,
)

# Try to import CompositorProtocol, create fallback if not available
try:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        CompositorProtocol,
    )
except ImportError:
    from typing import Any, Protocol, runtime_checkable

    @runtime_checkable
    class CompositorProtocol(Protocol):
        """Fallback CompositorProtocol definition."""

        def composite(self, *args, **kwargs) -> Any: ...


__all__ = [
    "AnimatorProtocol",
    "BrushCursorPosFn",
    "BrushToolFactoryProtocol",
    "CanvasStateProtocol",
    "CompositorProtocol",
    "DrawCursorUIFn",
    "ImageProcessorProtocol",
    "IStorageProvider",
    "MaskGeneratorProtocol",
    "PathGeneratorProtocol",
    "RevealMaskFn",
]
