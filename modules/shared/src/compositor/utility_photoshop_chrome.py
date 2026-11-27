"""Static Photoshop shell chrome: header, narrow toolbars and Layers panel frame.

Nothing here keeps state between calls. The pixel edges come in as a resolved
``PhotoshopShellLayout``, the fonts as loaded faces and the assets as loader
callables, so the painter can be reused by any owner of a shell cache and no
utility has to import another one.
"""

from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw, ImageFont

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    BLEND_FIELD_LEFT_RATIO,
    BLEND_FIELD_RIGHT_RATIO,
    BLEND_FIELD_TEXT_RATIO,
    CONTROLS_EDGE_INSET_PX,
    CONTROLS_MIN_GUTTER_PX,
    LEFT_TOOLBAR_ICONS,
    LEFT_TOOLBAR_YS,
    OPACITY_LABEL_RATIO,
    OPACITY_VALUE_RATIO,
    REFERENCE_SIZE,
    SIDEBAR_ICONS,
    SIDEBAR_YS,
    VIEWPORT_TRANSPARENT,
    PhotoshopShellLayout,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    PHOTOSHOP_UI_PALETTE as PALETTE,
)

type ShellFont = ImageFont.FreeTypeFont | ImageFont.ImageFont
# ``(category, file name, edge) -> icon``: supplied by the owner of the icon
# fallback cache, which decides where a missing decorative asset comes from.
IconLoader = Callable[[str, str, tuple[int, int]], Image.Image]
LogoLoader = Callable[[int], Image.Image]


def _draw_header_chrome(
    draw: ImageDraw.ImageDraw, output_size: tuple[int, int], header_height: int
) -> None:
    """Fill the header bar and stroke its bottom border."""
    draw.rectangle((0, 0, output_size[0], header_height), fill=PALETTE.surface_header)
    draw.line(
        (0, header_height - 1, output_size[0], header_height - 1),
        fill=PALETTE.border_default,
        width=2,
    )


def _paste_header_logo(
    shell: Image.Image,
    output_size: tuple[int, int],
    header_height: int,
    logo_box: int,
    logo_frame: Image.Image,
) -> None:
    """Composite the framed Ps logo into the header's left edge."""
    shell.alpha_composite(
        logo_frame,
        dest=(round(output_size[0] * 0.028), round((header_height - logo_box) / 2)),
    )


def _draw_window_controls(
    draw: ImageDraw.ImageDraw,
    control_left: int,
    control_right: int,
    control_top: int,
    control_bottom: int,
    icon_half: int,
) -> None:
    """Stroke segment separators and the undo, redo and share glyphs in the pod."""
    center_y = (control_top + control_bottom) // 2
    segment_width = (control_right - control_left) // 3
    for separator in (control_left + segment_width, control_left + segment_width * 2):
        draw.line(
            (separator, control_top + 8, separator, control_bottom - 8),
            fill=PALETTE.border_default,
            width=2,
        )
    undo_center = control_left + segment_width // 2
    redo_center = control_left + segment_width + segment_width // 2
    share_center = control_left + segment_width * 2 + segment_width // 2
    share_top = center_y - 13
    share_bottom = center_y + 13
    glyph_segments = (
        (undo_center + icon_half, center_y, undo_center - icon_half + 5, center_y),
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y - 9),
        (undo_center - icon_half + 5, center_y, undo_center + 2, center_y + 9),
        (redo_center - icon_half, center_y, redo_center + icon_half - 5, center_y),
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y - 9),
        (redo_center + icon_half - 5, center_y, redo_center - 2, center_y + 9),
        (share_center, share_bottom, share_center, share_top),
        (share_center, share_top, share_center - 9, share_top + 10),
        (share_center, share_top, share_center + 9, share_top + 10),
        (share_center - 15, share_bottom, share_center + 15, share_bottom),
        (share_center - 15, share_bottom, share_center - 15, share_bottom - 9),
        (share_center + 15, share_bottom, share_center + 15, share_bottom - 9),
    )
    for segment in glyph_segments:
        draw.line(segment, fill=PALETTE.glyph_primary, width=4)


def _draw_native_header(
    shell: Image.Image,
    output_size: tuple[int, int],
    layout: PhotoshopShellLayout,
    display_font: ShellFont,
    load_logo: LogoLoader,
) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    header_height = layout.header_height
    _draw_header_chrome(draw, output_size, header_height)
    _paste_header_logo(
        shell,
        output_size,
        header_height,
        layout.header_logo_px,
        load_logo(layout.header_logo_px),
    )
    draw.text(
        (round(output_size[0] * 0.095), round(header_height * 0.34)),
        "Menu  ⌄",
        font=display_font,
        fill=PALETTE.text_primary,
    )
    control_left = round(output_size[0] * 0.64)
    control_top = round(header_height * 0.12)
    control_right = round(output_size[0] * 0.93)
    control_bottom = header_height - control_top
    draw.rounded_rectangle(
        (control_left, control_top, control_right, control_bottom),
        radius=8,
        fill=PALETTE.surface_base,
        outline=PALETTE.border_default,
        width=2,
    )
    _draw_window_controls(
        draw,
        control_left,
        control_right,
        control_top,
        control_bottom,
        max(12, round(output_size[0] * 0.014)),
    )


def _toolbar_icon_column(
    shell: Image.Image,
    output_size: tuple[int, int],
    left: int,
    right: int,
    icons: Sequence[str],
    ys: Sequence[int],
    icon_size: int,
    category: str,
    load_icon: IconLoader,
) -> None:
    """Paste one vertical strip of icons centered between left and right."""
    x = left + (right - left - icon_size) // 2
    for name, reference_y in zip(icons, ys):
        icon = load_icon(category, name, (icon_size, icon_size))
        y = round(reference_y * output_size[1] / REFERENCE_SIZE[1])
        shell.alpha_composite(icon, dest=(x, y))


def _draw_narrow_toolbars(
    shell: Image.Image,
    output_size: tuple[int, int],
    layout: PhotoshopShellLayout,
    load_icon: IconLoader,
) -> None:
    draw = ImageDraw.Draw(shell, "RGBA")
    workspace_bottom = layout.panel_bounds[3]
    left, top, right, _ = layout.left_toolbar
    draw.rectangle((left, top, right, workspace_bottom), fill=PALETTE.surface_raised)
    right_left, _, right_right, _ = layout.right_toolbar
    draw.rectangle(
        (right_left, top, right_right, workspace_bottom), fill=PALETTE.surface_base
    )
    _toolbar_icon_column(
        shell,
        output_size,
        left,
        right,
        LEFT_TOOLBAR_ICONS,
        LEFT_TOOLBAR_YS,
        layout.toolbar_icon_px,
        "toolbar",
        load_icon,
    )
    sidebar_size = layout.sidebar_icon_px
    sidebar_x = right_left + max(
        8, round((right_right - right_left - sidebar_size) / 2)
    )
    _toolbar_icon_column(
        shell,
        output_size,
        sidebar_x,
        sidebar_x + sidebar_size,
        SIDEBAR_ICONS,
        SIDEBAR_YS,
        sidebar_size,
        "sidebar",
        load_icon,
    )


def _draw_panel_tabs(
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_top: int,
    panel_right: int,
    tab_height: int,
    text_font: ShellFont,
    small_font: ShellFont,
    output_size: tuple[int, int],
    controls_height: int,
) -> None:
    """Draw the Layers/Channels/Paths tab strip with its accent underline."""
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_top + tab_height),
        fill=PALETTE.surface_tab_strip,
    )
    draw.text(
        (panel_left + 24, panel_top + 10),
        "Layers",
        font=text_font,
        fill=PALETTE.text_primary,
    )
    draw.text(
        (panel_left + 150, panel_top + 10),
        "Channels",
        font=text_font,
        fill=PALETTE.text_muted,
    )
    draw.text(
        (panel_left + 285, panel_top + 10),
        "Paths",
        font=text_font,
        fill=PALETTE.text_muted,
    )
    draw.line(
        (
            panel_left + 18,
            panel_top + tab_height - 3,
            panel_left + 155,
            panel_top + tab_height - 3,
        ),
        fill=PALETTE.accent_primary,
        width=max(2, round(output_size[0] / 540)),
    )
    _draw_panel_controls_row(
        draw,
        panel_left,
        panel_top,
        panel_right,
        tab_height,
        small_font,
        output_size,
        controls_height,
    )


def _draw_panel_controls_row(
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_top: int,
    panel_right: int,
    tab_height: int,
    small_font: ShellFont,
    output_size: tuple[int, int],
    controls_height: int,
) -> None:
    """Draw the blend-mode, opacity and lock controls under the tabs.

    The blend field, the ``OPACITY`` label and its value sit at panel-width
    ratios (L-4). Their offsets used to be absolute pixels, so ``100%`` landed at
    ``panel_left + 800`` whatever the panel was, and ran off the row below
    roughly 900 px. The ratios are calibrated against those offsets, which keeps
    the certified 1080-wide panel exactly where it was.
    """
    controls_top = panel_top + tab_height
    panel_width = panel_right - panel_left
    draw.rectangle(
        (panel_left, controls_top, panel_right, controls_top + controls_height),
        fill=PALETTE.surface_base,
    )
    field_left = panel_left + max(
        CONTROLS_EDGE_INSET_PX, round(panel_width * BLEND_FIELD_LEFT_RATIO)
    )
    opacity_left = panel_left + round(panel_width * OPACITY_LABEL_RATIO)
    field_right = min(
        panel_left + round(panel_width * BLEND_FIELD_RIGHT_RATIO),
        opacity_left - CONTROLS_MIN_GUTTER_PX,
    )
    field_right = max(field_right, field_left + CONTROLS_MIN_GUTTER_PX)
    draw.rounded_rectangle(
        (field_left, controls_top + 18, field_right, controls_top + 58),
        radius=4,
        fill=PALETTE.control_field,
        outline=PALETTE.control_field_border,
    )
    draw.text(
        (panel_left + round(panel_width * BLEND_FIELD_TEXT_RATIO), controls_top + 28),
        "Normal",
        font=small_font,
        fill=PALETTE.text_primary,
    )
    draw.text(
        (opacity_left, controls_top + 28),
        "OPACITY",
        font=small_font,
        fill=PALETTE.text_muted,
    )
    draw.text(
        (panel_left + round(panel_width * OPACITY_VALUE_RATIO), controls_top + 28),
        "100%",
        font=small_font,
        fill=PALETTE.text_primary,
    )
    draw.text(
        (panel_left + 24, controls_top + 73),
        "Lock:   ▦   ◇   ✥   ▣",
        font=small_font,
        fill=PALETTE.text_muted,
    )


def _draw_panel_footer(
    shell: Image.Image,
    draw: ImageDraw.ImageDraw,
    panel_left: int,
    panel_right: int,
    panel_bottom: int,
    footer_icon_size: int,
    footer_y: int,
    footer_height: int,
    load_icon: IconLoader,
) -> None:
    """Stroke the footer divider and paste the footer action icons."""
    draw.line(
        (
            panel_left,
            panel_bottom - footer_height,
            panel_right,
            panel_bottom - footer_height,
        ),
        fill=PALETTE.border_default,
        width=2,
    )
    footer_icons = (
        ("icon_link.png", panel_left + 28),
        ("icon_fx.png", panel_left + 92),
        ("icon_mask.png", panel_left + 156),
        ("icon_folder.png", panel_right - 250),
        ("icon_+.png", panel_right - 172),
        ("icon_delete.png", panel_right - 94),
    )
    for icon_name, icon_x in footer_icons:
        icon = load_icon("layers", icon_name, (footer_icon_size, footer_icon_size))
        shell.alpha_composite(icon, dest=(icon_x, footer_y))


def _draw_static_layers_panel(
    shell: Image.Image,
    output_size: tuple[int, int],
    layout: PhotoshopShellLayout,
    text_font: ShellFont,
    small_font: ShellFont,
    load_icon: IconLoader,
) -> None:
    panel_left, panel_top, panel_right, panel_bottom = layout.panel_bounds
    draw = ImageDraw.Draw(shell, "RGBA")
    draw.rectangle(
        (panel_left, panel_top, panel_right, panel_bottom), fill=PALETTE.surface_base
    )
    _draw_panel_tabs(
        draw,
        panel_left,
        panel_top,
        panel_right,
        layout.tab_height,
        text_font,
        small_font,
        output_size,
        layout.controls_height,
    )
    footer_icon_size = layout.footer_icon_px
    footer_top = panel_bottom - layout.footer_height
    _draw_panel_footer(
        shell,
        draw,
        panel_left,
        panel_right,
        panel_bottom,
        footer_icon_size,
        footer_top + (panel_bottom - footer_top - footer_icon_size) // 2,
        layout.footer_height,
        load_icon,
    )


def paint_static_shell(
    output_size: tuple[int, int],
    layout: PhotoshopShellLayout,
    display_font: ShellFont,
    panel_font: ShellFont,
    small_font: ShellFont,
    load_logo: LogoLoader,
    load_icon: IconLoader,
) -> Image.Image:
    """Return the frame-invariant shell chrome for one output size.

    The header, both toolbars, the tab strip, the controls row and the footer
    depend on nothing but the output size, so the caller builds this once per
    size and composites each frame's Layers rows onto a copy of it (P-2). The
    document viewport stays transparent: the compositor paints there.
    """
    shell = Image.new("RGBA", output_size, VIEWPORT_TRANSPARENT)
    _draw_native_header(shell, output_size, layout, display_font, load_logo)
    _draw_narrow_toolbars(shell, output_size, layout, load_icon)
    _draw_static_layers_panel(
        shell, output_size, layout, panel_font, small_font, load_icon
    )
    return shell


__all__ = ["IconLoader", "LogoLoader", "ShellFont", "paint_static_shell"]
