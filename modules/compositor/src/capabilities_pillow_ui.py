"""
Purpose: Renderer khusus untuk panel Layers (Bottom Drawer) yang menyerupai antarmuka Photoshop iPad.
"""

import os

from PIL import Image, ImageDraw

from modules.shared.src.compositor.taxonomy_compositor_adapter_vo import AdapterInfo, PSColors
from modules.shared.src.common.contract_adapter_protocol import UIRendererPort

# ── Local constants ──────────────────────────────────────────────────
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
LAYERS_PANEL_HEIGHT = 300
ICONS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "icons")


class AdapterPillowUI(UIRendererPort):
    """Renders the layers panel at the bottom of the screen."""

    def __init__(self) -> None:
        self.fonts: dict[str, object] = {}

    def draw_icon(self, frame: Image.Image, icon: Image.Image, x: int, y: int) -> None:
        if icon.mode == "RGBA":
            frame.paste(icon, (x, y), icon)
        else:
            frame.paste(icon, (x, y))

    # [Public]
    def draw(self, draw: ImageDraw.ImageDraw, frame: Image.Image, layers: list[dict[str, object]], active_idx: int) -> None:
        panel_x = 0
        panel_y = VIDEO_HEIGHT - LAYERS_PANEL_HEIGHT
        panel_w = VIDEO_WIDTH
        panel_h = LAYERS_PANEL_HEIGHT
        draw.rectangle([panel_x, panel_y, panel_x + panel_w, panel_y + panel_h], fill=PSColors.PANEL)
        draw.line([(panel_x, panel_y), (panel_x + panel_w, panel_y)], fill=PSColors.BORDER)
        self._draw_tabs(draw, panel_x, panel_y, panel_w)
        icons = self._load_layer_icons()
        self._draw_lock_status(draw, frame, panel_x, panel_y, icons)
        self._draw_layer_list(draw, frame, layers, active_idx, panel_x, panel_y, icons)
        self._draw_footer(frame, panel_x, icons)

    # [Helper]
    def _draw_tabs(self, draw: ImageDraw.ImageDraw, x: int, y: int, w: int) -> None:
        tab_h = 36
        draw.rectangle([x, y, x + w, y + tab_h], fill=PSColors.LAYER_TAB)
        draw.text((x + 20, y + 10), "Layers", font=self.fonts.get("bold"), fill=PSColors.TEXT)
        draw.text((x + 90, y + 10), "Channels", font=self.fonts.get("std"), fill=PSColors.MUTED)
        draw.text((x + 180, y + 10), "Paths", font=self.fonts.get("std"), fill=PSColors.MUTED)
        draw.line([(x + 15, y + 34), (x + 70, y + 34)], fill=PSColors.ACCENT, width=2)

    # [Helper]
    def _load_layer_icons(self) -> dict[str, Image.Image]:
        icons: dict[str, Image.Image] = {}
        icon_map = {"eye_on": "icon_eye.png", "eye_off": "icon_eye_disable.png", "lock": "icon_lock.png", "unlock": "icon_unlock.png", "link": "icon_link.png", "fx": "icon_fx.png", "mask": "icon_mask.png", "adjustment": "icon_add+.png", "group": "icon_group.png", "delete": "icon_delete.png", "new": "icon_+.png", "folder": "icon_folder.png"}
        for key, fname in icon_map.items():
            path = os.path.join(ICONS_DIR, "layers", fname)
            if os.path.exists(path):
                try:
                    size = (16, 16) if key in ("eye_on", "eye_off", "lock", "unlock") else (24, 24)
                    icons[key] = Image.open(path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)
                except (OSError, ImportError):
                    continue
        return icons

    # [Helper]
    def _draw_lock_status(self, draw: ImageDraw.ImageDraw, frame: Image.Image, x: int, y: int, icons: dict[str, Image.Image]) -> None:
        lock_y = y + 50
        draw.text((x + 12, lock_y + 2), "Lock:", fill=PSColors.MUTED, font=self.fonts.get("sm"))
        if "unlock" in icons:
            self.draw_icon(frame, icons["unlock"], x + 50, lock_y + 2)

    # [Helper]
    def _draw_layer_list(self, draw: ImageDraw.ImageDraw, frame: Image.Image, layers: list[dict[str, object]], active_idx: int, panel_x: int, panel_y: int, icons: dict[str, Image.Image]) -> None:
        list_y = panel_y + 90
        layer_h = 50
        for i, layer in enumerate(layers[::-1]):
            layer_y = list_y + (i * layer_h)
            if (len(layers) - 1 - i) == active_idx:
                draw.rectangle([panel_x, layer_y, panel_x + VIDEO_WIDTH, layer_y + layer_h], fill=PSColors.SELECTED)
            eye_x, eye_y = panel_x + 10, layer_y + 17
            eye_key = "eye_on" if layer.get("visible", True) else "eye_off"
            if eye_key in icons:
                self.draw_icon(frame, icons[eye_key], eye_x, eye_y)
            else:
                draw.ellipse([eye_x, eye_y, eye_x + 16, eye_y + 16], outline=PSColors.TEXT)
            thumb_x, thumb_y = panel_x + 35, layer_y + 7
            draw.rectangle([thumb_x, thumb_y, thumb_x + 36, thumb_y + 36], fill=(255, 255, 255))
            if layer.get("type") == "group" and "folder" in icons:
                self.draw_icon(frame, icons["folder"].resize((24, 24), Image.Resampling.LANCZOS), thumb_x + 6, thumb_y + 6)
            draw.text((thumb_x + 46, layer_y + 15), layer.get("name", "Layer"), font=self.fonts.get("std"), fill=PSColors.TEXT)
            if layer.get("locked") and "lock" in icons:
                self.draw_icon(frame, icons["lock"], VIDEO_WIDTH - 35, layer_y + 17)
            draw.line([(panel_x, layer_y + layer_h), (panel_x + VIDEO_WIDTH, layer_y + layer_h)], fill=PSColors.DIVIDER)

    # [Helper]
    def _draw_footer(self, frame: Image.Image, panel_x: int, icons: dict[str, Image.Image]) -> None:
        action_y = VIDEO_HEIGHT - 36
        lx = panel_x + 15
        for name in ["link", "fx", "mask", "adjustment"]:
            if name in icons:
                self.draw_icon(frame, icons[name], lx, action_y + 6)
            lx += 35
        rx = VIDEO_WIDTH - (3 * 35) - 10
        for name in ["group", "new", "delete"]:
            if name in icons:
                self.draw_icon(frame, icons[name], rx, action_y + 6)
            rx += 35

    # [Public]
    def get_adapter_info(self) -> AdapterInfo:
        return AdapterInfo(name="Pillow Layers Panel Renderer", version="1.0.0", library_name="Pillow", library_version="N/A", capabilities=("ui_rendering", "layers_panel"))

    # [Public]
    def health_check(self) -> bool:
        return os.path.exists(ICONS_DIR)

    # ── UIRendererPort contract ──────────────────────────────────────
    def render_cursor(self, image: object, pos: object, tool: object) -> object:
        return image

    def render_overlay(self, image: object, overlay: object) -> object:
        return image
