"""
Module: Adapter_Pillow_Cursor.py

Tujuan:
    Mirender overlay kursor alat (move, brush, hand) pada frame.

Masalah:
    Visualisasi interaksi pengguna (posisi kursor) harus dirender di atas frame simulasi.

Solusi:
    PillowCursorAdapter yang menempelkan ikon kursor pada koordinat tertentu menggunakan alpha blending.
"""

from pathlib import Path
from typing import Any, Literal

from PIL import Image

from src.infrastructure._03_external.external_protocol import (
    CursorOverlayPort,
    Vector2,
)

# Cursor icon paths (relative to project root - adjusted for infrastructure location)
CURSOR_ICONS_DIR = (
    Path(__file__).parent.parent.parent.parent.parent
    / "assets"
    / "ui_icons"
    / "toolbar"
)
HAND_ICON_PATH = CURSOR_ICONS_DIR / "icon_hand.png"
BRUSH_ICON_PATH = CURSOR_ICONS_DIR / "icon_brush.png"


class PillowCursorAdapter(CursorOverlayPort):
    def __init__(self, icon_size: int = 40):
        self.icon_size = icon_size
        self._icons: dict[str, Image.Image | None] = {
            "hand": None,
            "brush": None,
            "move": None,
            "zoom": None,
            "text": None,
        }
        self._load_icons()

    def _load_icons(self) -> None:
        icon_map = {
            "hand": HAND_ICON_PATH,
            "brush": BRUSH_ICON_PATH,
            "move": CURSOR_ICONS_DIR / "icon_move.png",
            "zoom": CURSOR_ICONS_DIR / "icon_zoom.png",
            "text": CURSOR_ICONS_DIR / "icon_text.png",
        }
        try:
            for key, path in icon_map.items():
                if path.exists():
                    self._icons[key] = (
                        Image.open(path)
                        .convert("RGBA")
                        .resize(
                            (self.icon_size, self.icon_size), Image.Resampling.LANCZOS
                        )
                    )
        except Exception as e:
            print(f"Warning: Could not load cursor icons in infrastructure: {e}")

    def overlay_cursor(
        self,
        frame: Any,
        position: Vector2,
        cursor_type: Literal["hand", "brush", "move", "zoom", "text"] = "hand",
        visible: bool = True,
    ) -> Any:
        if not visible or not isinstance(frame, Image.Image):
            return frame

        icon = self._icons.get(cursor_type)
        if icon is None:
            # Fallback for common aliases
            if cursor_type == "grab":
                icon = self._icons.get("move")

            if icon is None:
                return frame

        paste_x = int(position.x - self.icon_size // 2)
        paste_y = int(position.y - self.icon_size // 2)

        # Allow partial off-screen rendering for smoother movement
        frame.paste(icon, (paste_x, paste_y), icon)
        return frame
