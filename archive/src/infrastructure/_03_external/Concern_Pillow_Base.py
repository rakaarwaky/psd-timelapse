"""
Module: Concern_Pillow_Base.py

Tujuan:
    Base class untuk seluruh renderer UI berbasis Pillow.

Masalah:
    Duplikasi fungsi pemuatan font dan penempelan ikon di banyak kelas renderer UI.

Solusi:
    BaseRenderer yang menyediakan utilitas bersama untuk manajemen font Inter dan fungsi draw_icon.
"""

try:
    from PIL import Image, ImageDraw

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]

try:
    from mdi_pil import MDI  # type: ignore[import-not-found]

    HAS_MDI = True
except ImportError:
    HAS_MDI = False
    MDI = None

from .Concern_Pillow_Constants import load_font


class BaseRenderer:
    """Base class for all UI renderers."""

    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow not installed")

        self.fonts = {
            "std": load_font(12),
            "bold": load_font(12),
            "sm": load_font(11),
            "lg": load_font(13),
            "xs": load_font(10),
        }

    def draw_icon(self, frame: Image.Image, icon: Image.Image, x: int, y: int) -> None:
        """Helper to safely paste RGBA icons."""
        if icon:
            frame.paste(icon, (int(x), int(y)), icon)

    def draw_mdi_fallback(  # noqa: PLR0913
        self,
        frame: Image.Image,
        name: str,
        x: int,
        y: int,
        size: int = 24,
        color: tuple[int, int, int] = (200, 200, 200),
    ) -> None:
        """Draw MDI icon as fallback."""
        if HAS_MDI:
            try:
                icon = MDI(name, size=size, color=color)
                pil_icon = icon.as_pil_image()
                frame.paste(pil_icon, (int(x), int(y)), pil_icon)
            except Exception:
                pass
