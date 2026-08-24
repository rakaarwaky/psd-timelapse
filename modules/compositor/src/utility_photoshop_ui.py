import functools
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from modules.compositor.src.utility_frame_composer import (
    clean_layer_name,
    is_layer_active_at_frame,
    validate_visible_range,
)
from modules.compositor.src.utility_lru_cache import lru_lookup, lru_store
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DOCUMENT_BOTTOM_RATIO,
    DOCUMENT_LEFT_RATIO,
    DOCUMENT_RIGHT_RATIO,
    DOCUMENT_TOP_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    MIN_LAYERS_PANEL_HEIGHT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    validate_positive_size,
)

_REFERENCE_SIZE = (706, 1600)
_REFERENCE_PANEL_HEIGHT = max(
    round(MIN_LAYERS_PANEL_HEIGHT),
    round(_REFERENCE_SIZE[0] * LAYERS_PANEL_WIDTH_RATIO),
)
_DOCUMENT_RECT = (
    round(_REFERENCE_SIZE[0] * DOCUMENT_LEFT_RATIO),
    round(_REFERENCE_SIZE[1] * DOCUMENT_TOP_RATIO),
    round(_REFERENCE_SIZE[0] * DOCUMENT_RIGHT_RATIO),
    round(_REFERENCE_SIZE[1] * DOCUMENT_BOTTOM_RATIO),
)
_WORKSPACE_TOP = 83
_LEFT_TOOLBAR_RIGHT = 58
_RIGHT_TOOLBAR_LEFT = 648
_CANVAS_COLOR = (83, 83, 83, 255)
_PANEL_COLOR = (38, 38, 38, 255)
_TOOLBAR_COLOR = (43, 43, 43, 255)
_BORDER_COLOR = (62, 62, 62, 255)
_TEXT_COLOR = (224, 224, 224, 255)
_MUTED_COLOR = (149, 149, 149, 255)
_ACCENT_COLOR = (38, 128, 235, 255)
_SELECTED_COLOR = (61, 61, 61, 255)
_LAYER_ROW_HEIGHT = 66
_DOCUMENT_FILL_SCALE = 1.54


def _scale_rect(
    rect: tuple[int, int, int, int], output_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    scale_x = output_size[0] / _REFERENCE_SIZE[0]
    scale_y = output_size[1] / _REFERENCE_SIZE[1]
    return (
        round(rect[0] * scale_x),
        round(rect[1] * scale_y),
        round(rect[2] * scale_x),
        round(rect[3] * scale_y),
    )


def photoshop_document_rect(output_size: tuple[int, int]) -> tuple[int, int, int, int]:
    """Return the adaptive Photoshop document viewport above the Layers panel."""
    left, top, right, _ = _scale_rect(_DOCUMENT_RECT, output_size)
    _, panel_top, _, _ = _layers_panel_bounds(output_size)
    return left, top, right, panel_top


def _layers_panel_bounds(output_size: tuple[int, int]) -> tuple[int, int, int, int]:
    panel_height = max(
        round(MIN_LAYERS_PANEL_HEIGHT),
        round(output_size[0] * LAYERS_PANEL_WIDTH_RATIO),
    )
    return 0, output_size[1] - panel_height, output_size[0], output_size[1]


def photoshop_safe_area_geometry(
    output_size: tuple[int, int],
) -> dict[str, tuple[int, int, int, int]]:
    """Return runtime Photoshop shell regions for safe-area diagnostics."""
    validate_positive_size(output_size, "Photoshop UI output size must be positive")
    width, height = output_size
    header_height = max(64, round(width * 0.074))
    workspace_top = round(_WORKSPACE_TOP * height / _REFERENCE_SIZE[1])
    _, panel_top, _, panel_bottom = _layers_panel_bounds(output_size)
    left_toolbar_right = round(_LEFT_TOOLBAR_RIGHT * width / _REFERENCE_SIZE[0])
    right_toolbar_left = round(_RIGHT_TOOLBAR_LEFT * width / _REFERENCE_SIZE[0])
    document_left, document_top, document_right, document_bottom = (
        photoshop_document_rect(output_size)
    )
    document_margin = max(12, round(width * 0.012))
    document_safe = (
        document_left + document_margin,
        document_top + document_margin,
        document_right - document_margin,
        document_bottom - document_margin,
    )
    return {
        "output": (0, 0, width, height),
        "header": (0, 0, width, header_height),
        "workspace": (0, workspace_top, width, panel_top),
        "left_toolbar": (0, workspace_top, left_toolbar_right, panel_top),
        "right_toolbar": (right_toolbar_left, workspace_top, width, panel_top),
        "document_viewport": (
            document_left,
            document_top,
            document_right,
            document_bottom,
        ),
        "document_safe": document_safe,
        "layers_panel": (0, panel_top, width, panel_bottom),
    }


@functools.lru_cache(maxsize=64)
def _font(
    size: int, bold: bool = False
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    filename = "InterVariable.ttf"
    if bold:
        filename = "InterVariable.ttf"
    path = Path(__file__).resolve().parents[3] / "assets" / "fonts" / filename
    if path.is_file():
        return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _asset_path(*parts: str) -> Path:
    return Path(__file__).resolve().parents[3] / "assets" / Path(*parts)


@functools.lru_cache(maxsize=128)
def _load_icon(category: str, name: str, size: tuple[int, int]) -> Image.Image:
    path = _asset_path("ui_icons", category, name)
    if not path.is_file():
        raise FileNotFoundError(f"Photoshop UI icon is missing: {path}")
    return Image.open(path).convert("RGBA").resize(size, Image.Resampling.BILINEAR)


_THUMBNAIL_CACHE: dict[tuple[int, int, int], Image.Image] = {}


def _get_layer_thumbnail(raw_image: Image.Image, thumb_w: int, thumb_h: int) -> Image.Image:
    cache_key = (id(raw_image), thumb_w, thumb_h)
    cached = _THUMBNAIL_CACHE.get(cache_key)
    if cached is not None:
        return cached
    thumbnail = raw_image.convert("RGBA").resize((thumb_w, thumb_h), Image.Resampling.BILINEAR)
    _THUMBNAIL_CACHE[cache_key] = thumbnail
    return thumbnail


def _paste_icon(
    canvas: Image.Image, icon: Image.Image, position: tuple[int, int]
) -> None:
    canvas.alpha_composite(icon, dest=position)


def _draw_native_header(shell: Image.Image, output_size: tuple[int, int]) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    header_height = max(64, round(output_size[0] * 0.074))
    draw.rectangle((0, 0, output_size[0], header_height), fill=(30, 30, 30, 255))
    draw.line(
        (0, header_height - 1, output_size[0], header_height - 1),
        fill=_BORDER_COLOR,
        width=2,
    )
    logo_box = max(34, round(output_size[0] * 0.042))
    logo_path = _asset_path("ui_icons", "header", "Ps_logo.png")
    if not logo_path.is_file():
        raise FileNotFoundError(f"Photoshop logo asset is missing: {logo_path}")
    logo = Image.open(logo_path).convert("RGBA")
    logo.thumbnail((logo_box - 10, logo_box - 10), Image.Resampling.LANCZOS)
    logo_frame = Image.new("RGBA", (logo_box, logo_box), (0, 30, 54, 255))
    logo_frame.alpha_composite(
        logo, dest=((logo_box - logo.width) // 2, (logo_box - logo.height) // 2)
    )
    shell.alpha_composite(
        logo_frame,
        dest=(round(output_size[0] * 0.028), round((header_height - logo_box) / 2)),
    )
    header_font = _font(max(14, round(output_size[0] * 0.018)))
    draw.text(
        (round(output_size[0] * 0.095), round(header_height * 0.34)),
        "Menu  ⌄",
        font=header_font,
        fill=_TEXT_COLOR,
    )
    control_left = round(output_size[0] * 0.64)
    control_top = round(header_height * 0.12)
    control_right = round(output_size[0] * 0.93)
    control_bottom = header_height - control_top
    draw.rounded_rectangle(
        (control_left, control_top, control_right, control_bottom),
        radius=8,
        fill=_PANEL_COLOR,
        outline=_BORDER_COLOR,
        width=2,
    )
    icon_color = (210, 210, 210, 255)
    center_y = (control_top + control_bottom) // 2
    segment_width = (control_right - control_left) // 3
    for separator in (control_left + segment_width, control_left + segment_width * 2):
        draw.line(
            (separator, control_top + 8, separator, control_bottom - 8),
            fill=_BORDER_COLOR,
            width=2,
        )
    icon_half = max(12, round(output_size[0] * 0.014))
    undo_center = control_left + segment_width // 2
    redo_center = control_left + segment_width + segment_width // 2
    share_center = control_left + segment_width * 2 + segment_width // 2
    draw.line(
        (undo_center + icon_half, center_y, undo_center - icon_half + 5, center_y),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y - 9),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y + 9),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (redo_center - icon_half, center_y, redo_center + icon_half - 5, center_y),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y - 9),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y + 9),
        fill=icon_color,
        width=4,
    )
    share_top = center_y - 13
    share_bottom = center_y + 13
    draw.line(
        (share_center, share_bottom, share_center, share_top), fill=icon_color, width=4
    )
    draw.line(
        (share_center, share_top, share_center - 9, share_top + 10),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (share_center, share_top, share_center + 9, share_top + 10),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (share_center - 15, share_bottom, share_center + 15, share_bottom),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (share_center - 15, share_bottom, share_center - 15, share_bottom - 9),
        fill=icon_color,
        width=4,
    )
    draw.line(
        (share_center + 15, share_bottom, share_center + 15, share_bottom - 9),
        fill=icon_color,
        width=4,
    )


def _draw_narrow_toolbars(shell: Image.Image, output_size: tuple[int, int]) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    workspace_left, workspace_top, workspace_right, workspace_bottom = _scale_rect(
        (0, _WORKSPACE_TOP, _REFERENCE_SIZE[0], _REFERENCE_SIZE[1]), output_size
    )
    _, _, _, workspace_bottom = _layers_panel_bounds(output_size)
    draw.rectangle(
        (workspace_left, workspace_top, workspace_right, workspace_bottom),
        fill=_CANVAS_COLOR,
    )
    left, top, right, _ = _scale_rect(
        (0, _WORKSPACE_TOP, _LEFT_TOOLBAR_RIGHT, _REFERENCE_SIZE[1]), output_size
    )
    bottom = workspace_bottom
    draw.rectangle((left, top, right, bottom), fill=_TOOLBAR_COLOR)
    right_left, _, right_right, _ = _scale_rect(
        (_RIGHT_TOOLBAR_LEFT, _WORKSPACE_TOP, _REFERENCE_SIZE[0], _REFERENCE_SIZE[1]),
        output_size,
    )
    draw.rectangle((right_left, top, right_right, bottom), fill=_PANEL_COLOR)
    icon_size = max(16, round(output_size[0] * 0.026))
    left_icons = (
        "icon_move.png",
        "icon_marquee.png",
        "icon_lasso.png",
        "icon_wand.png",
        "icon_crop.png",
        "icon_brush.png",
        "icon_eraser.png",
        "icon_gradient.png",
        "icon_eyedropper.png",
        "icon_text.png",
        "icon_hand.png",
        "icon_zoom.png",
        "icon_mac_cursor.png",
    )
    y_positions = (112, 187, 262, 337, 412, 487, 562, 637, 712, 787, 862, 937, 1012)
    x = left + (right - left - icon_size) // 2
    for name, reference_y in zip(left_icons, y_positions):
        icon = _load_icon("toolbar", name, (icon_size, icon_size))
        y = round(reference_y * output_size[1] / _REFERENCE_SIZE[1])
        _paste_icon(shell, icon, (x, y))
    sidebar_icons = (
        "icon_layer.png",
        "icon_setting.png",
        "icon_color_palette.png",
        "icon_history.png",
    )
    sidebar_y = (112, 180, 248, 316)
    sidebar_size = max(16, round(output_size[0] * 0.024))
    sidebar_x = right_left + max(
        8, round((right_right - right_left - sidebar_size) / 2)
    )
    for name, reference_y in zip(sidebar_icons, sidebar_y):
        icon = _load_icon("sidebar", name, (sidebar_size, sidebar_size))
        y = round(reference_y * output_size[1] / _REFERENCE_SIZE[1])
        _paste_icon(shell, icon, (sidebar_x, y))


def _draw_static_layers_panel(
    shell: Image.Image, output_size: tuple[int, int]
) -> None:
    panel_left, panel_top, panel_right, panel_bottom = _layers_panel_bounds(output_size)
    draw = ImageDraw.Draw(shell, "RGBA")
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_bottom), fill=_PANEL_COLOR
    )
    tab_height = max(34, round(36 * output_size[1] / _REFERENCE_SIZE[1]))
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_top + tab_height),
        fill=(50, 50, 50, 255),
    )
    text_font = _font(max(14, round(15 * output_size[0] / _REFERENCE_SIZE[0])))
    small_font = _font(max(12, round(12 * output_size[0] / _REFERENCE_SIZE[0])))
    draw.text(
        (panel_left + 24, panel_top + 10), "Layers", font=text_font, fill=_TEXT_COLOR
    )
    draw.text(
        (panel_left + 150, panel_top + 10),
        "Channels",
        font=text_font,
        fill=_MUTED_COLOR,
    )
    draw.text(
        (panel_left + 285, panel_top + 10), "Paths", font=text_font, fill=_MUTED_COLOR
    )
    draw.line(
        (
            panel_left + 18,
            panel_top + tab_height - 3,
            panel_left + 155,
            panel_top + tab_height - 3,
        ),
        fill=_ACCENT_COLOR,
        width=max(2, round(output_size[0] / 540)),
    )

    controls_top = panel_top + tab_height
    controls_height = max(92, round(112 * output_size[1] / _REFERENCE_SIZE[1]))
    draw.rectangle(
        (panel_left, controls_top, panel_right, controls_top + controls_height),
        fill=_PANEL_COLOR,
    )
    draw.rounded_rectangle(
        (panel_left + 22, controls_top + 18, panel_left + 590, controls_top + 58),
        radius=4,
        fill=(56, 56, 56, 255),
        outline=(0, 0, 0, 255),
    )
    draw.text(
        (panel_left + 38, controls_top + 28),
        "Normal",
        font=small_font,
        fill=_TEXT_COLOR,
    )
    draw.text(
        (panel_left + 645, controls_top + 28),
        "OPACITY",
        font=small_font,
        fill=_MUTED_COLOR,
    )
    draw.text(
        (panel_left + 800, controls_top + 28), "100%", font=small_font, fill=_TEXT_COLOR
    )
    draw.text(
        (panel_left + 24, controls_top + 73),
        "Lock:   ▦   ◇   ✥   ▣",
        font=small_font,
        fill=_MUTED_COLOR,
    )

    footer_top = panel_bottom - max(62, round(64 * output_size[1] / _REFERENCE_SIZE[1]))
    draw.line(
        (panel_left, footer_top, panel_right, footer_top), fill=_BORDER_COLOR, width=2
    )
    footer_icons = (
        ("icon_link.png", panel_left + 28),
        ("icon_fx.png", panel_left + 92),
        ("icon_mask.png", panel_left + 156),
        ("icon_folder.png", panel_right - 250),
        ("icon_+.png", panel_right - 172),
        ("icon_delete.png", panel_right - 94),
    )
    footer_icon_size = max(18, round(output_size[0] * 0.022))
    footer_y = footer_top + (panel_bottom - footer_top - footer_icon_size) // 2
    for icon_name, icon_x in footer_icons:
        icon = _load_icon("layers", icon_name, (footer_icon_size, footer_icon_size))
        _paste_icon(shell, icon, (icon_x, footer_y))


def _draw_dynamic_layers_panel(
    shell: Image.Image,
    output_size: tuple[int, int],
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    frame_index: int,
    active_layer_id: str | None,
) -> None:
    panel_left, panel_top, panel_right, panel_bottom = _layers_panel_bounds(output_size)
    draw = ImageDraw.Draw(shell, "RGBA")
    tab_height = max(34, round(36 * output_size[1] / _REFERENCE_SIZE[1]))
    controls_height = max(92, round(112 * output_size[1] / _REFERENCE_SIZE[1]))
    rows_top = panel_top + tab_height + controls_height

    visible_layers = list(reversed(layers))
    row_height = max(54, round(_LAYER_ROW_HEIGHT * output_size[1] / _REFERENCE_SIZE[1]))
    name_font = _font(max(14, round(16 * output_size[0] / _REFERENCE_SIZE[0])))
    thumb_size = max(32, round(42 * output_size[0] / _REFERENCE_SIZE[0]))
    for index, layer in enumerate(visible_layers):
        row_top = rows_top + index * row_height
        if row_top >= panel_bottom - row_height:
            break
        layer_name = clean_layer_name(layer.get("name", "Layer"))
        validated_range = validate_visible_range(layer.get("visible_range", [0, 0]))
        is_visible = (
            validated_range is not None
            and validated_range[0] <= frame_index <= validated_range[1]
        )
        if layer.get("id") == active_layer_id:
            draw.rectangle(
                (panel_left, row_top, panel_right, row_top + row_height),
                fill=_SELECTED_COLOR,
            )
        draw.line(
            (panel_left, row_top + row_height, panel_right, row_top + row_height),
            fill=(48, 48, 48, 255),
        )
        eye_x = panel_left + 22
        eye_y = row_top + (row_height - 18) // 2
        draw.ellipse(
            (eye_x, eye_y, eye_x + 16, eye_y + 16),
            outline=_TEXT_COLOR if is_visible else _MUTED_COLOR,
            width=2,
        )
        thumb_x = panel_left + 72
        thumb_y = row_top + (row_height - thumb_size) // 2
        draw.rectangle(
            (thumb_x, thumb_y, thumb_x + thumb_size, thumb_y + thumb_size),
            fill=(245, 245, 245, 255),
        )
        layer_data = layer_images.get(layer_name)
        if layer_data is not None:
            raw_image = layer_data[1]
            if isinstance(raw_image, Image.Image):
                thumb_target = max(1, thumb_size - 4)
                thumbnail = _get_layer_thumbnail(raw_image, thumb_target, thumb_target)
                _paste_icon(
                    shell,
                    thumbnail,
                    (
                        thumb_x + (thumb_size - thumbnail.width) // 2,
                        thumb_y + (thumb_size - thumbnail.height) // 2,
                    ),
                )
        draw.text(
            (thumb_x + thumb_size + 24, row_top + (row_height - 20) // 2),
            layer_name,
            font=name_font,
            fill=_TEXT_COLOR if is_visible else _MUTED_COLOR,
        )


def held_ui_manifest(
    layers: Sequence[Mapping[str, object]], total_frames: int
) -> tuple[dict[str, object], ...]:
    """Keep completed animation layers visible in the Photoshop Layers panel."""
    held: list[dict[str, object]] = []
    for layer in layers:
        copy = dict(layer)
        if copy.get("hold_after_animation", True) is True:
            validated_range = validate_visible_range(
                copy.get("visible_range", [0, total_frames - 1])
            )
            if validated_range is not None:
                copy["visible_range"] = [
                    validated_range[0],
                    max(total_frames - 1, validated_range[1]),
                ]
        held.append(copy)
    return tuple(held)


def active_layer_id(
    layers: Sequence[Mapping[str, object]], frame_index: int
) -> str | None:
    """Return the active animated layer for Photoshop panel highlighting."""
    active: str | None = None
    for layer in layers:
        if not is_layer_active_at_frame(layer, frame_index):
            continue
        active = str(layer.get("id", "")) or active
    return active


def _compose_photoshop_ui_frame(
    document: Image.Image,
    output_size: tuple[int, int],
    layers: Sequence[Mapping[str, object]] | None = None,
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]] | None = None,
    frame_index: int = 0,
    active_layer_id: str | None = None,
) -> Image.Image:
    """Place a composed PSD document inside a narrow, PSD-aware Photoshop shell."""
    if document.mode != "RGBA":
        document = document.convert("RGBA")
    validate_positive_size(output_size, "Photoshop UI output size must be positive")
    shell = Image.new("RGBA", output_size, _PANEL_COLOR)
    _draw_native_header(shell, output_size)
    _draw_narrow_toolbars(shell, output_size)
    document_rect = photoshop_document_rect(output_size)
    left, top, right, bottom = document_rect
    ImageDraw.Draw(shell, "RGBA").rectangle(document_rect, fill=_CANVAS_COLOR)
    target_width = right - left
    target_height = bottom - top
    document_scale = (
        min(target_width / document.width, target_height / document.height)
        * _DOCUMENT_FILL_SCALE
    )
    resized = document.resize(
        (
            max(1, round(document.width * document_scale)),
            max(1, round(document.height * document_scale)),
        ),
        Image.Resampling.LANCZOS,
    )
    destination = (
        left + (target_width - resized.width) // 2,
        top + (target_height - resized.height) // 2,
    )
    shell.alpha_composite(resized, dest=destination)
    _draw_dynamic_layers_panel(
        shell,
        output_size,
        layers or (),
        layer_images or {},
        frame_index,
        active_layer_id,
    )
    return shell


_STATIC_SHELL_CACHE_LIMIT = 16
_static_shell_cache: OrderedDict[
    tuple[int, int, tuple[int, int, int, int]], Image.Image
] = OrderedDict()


def _get_static_shell_base(
    output_size: tuple[int, int], document_rect: tuple[int, int, int, int]
) -> Image.Image:
    cache_key = (output_size[0], output_size[1], document_rect)
    cached = lru_lookup(_static_shell_cache, cache_key)
    if cached is not None:
        return cached.copy()

    shell = Image.new("RGBA", output_size, _PANEL_COLOR)
    _draw_native_header(shell, output_size)
    _draw_narrow_toolbars(shell, output_size)
    _draw_static_layers_panel(shell, output_size)
    alpha = shell.getchannel("A")
    ImageDraw.Draw(alpha).rectangle(document_rect, fill=0)
    shell.putalpha(alpha)
    lru_store(_static_shell_cache, cache_key, shell, _STATIC_SHELL_CACHE_LIMIT)
    return shell.copy()


_DYNAMIC_SHELL_CACHE: dict[tuple[tuple[int, int], tuple[int, int, int, int], str | None, tuple[bool, ...]], Image.Image] = {}


def prepare_photoshop_ui_shell(
    layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    frame_index: int,
    output_size: tuple[int, int],
    document_rect: tuple[int, int, int, int],
    total_frames: int,
) -> Image.Image:
    """Render the Photoshop shell with its document viewport transparent."""
    held = held_ui_manifest(layers, total_frames)
    active_id = active_layer_id(layers, frame_index)
    vis_list: list[bool] = []
    for layer in held:
        validated_range = validate_visible_range(layer.get("visible_range"))
        vis_list.append(
            validated_range is not None
            and validated_range[0] <= frame_index <= validated_range[1]
        )
    vis_states = tuple(vis_list)
    cache_key = (output_size, document_rect, active_id, vis_states)
    if cache_key in _DYNAMIC_SHELL_CACHE:
        return _DYNAMIC_SHELL_CACHE[cache_key].copy()

    shell = _get_static_shell_base(output_size, document_rect)
    _draw_dynamic_layers_panel(
        shell,
        output_size,
        held,
        layer_images,
        frame_index,
        active_id,
    )
    _DYNAMIC_SHELL_CACHE[cache_key] = shell
    return shell.copy()


__all__ = [
    "active_layer_id",
    "held_ui_manifest",
    "photoshop_document_rect",
    "photoshop_safe_area_geometry",
    "prepare_photoshop_ui_shell",
]
