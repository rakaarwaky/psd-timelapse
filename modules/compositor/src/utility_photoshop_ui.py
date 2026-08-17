"""Photoshop-like shell composition for rendered PSD frames."""

from pathlib import Path

from PIL import Image, ImageDraw

_REFERENCE_SIZE = (706, 1600)
# Coordinates measured from assets/Reference/screen.png.
_DOCUMENT_RECT = (112, 215, 580, 895)
_CANVAS_COLOR = (83, 83, 83, 255)


def compose_photoshop_ui_frame(
    document: Image.Image,
    output_size: tuple[int, int],
) -> Image.Image:
    """Place a composed PSD document inside the supplied Photoshop shell asset."""
    if document.mode != "RGBA":
        document = document.convert("RGBA")
    if output_size[0] <= 0 or output_size[1] <= 0:
        raise ValueError("Photoshop UI output size must be positive")

    shell_path = Path(__file__).resolve().parents[3] / "assets" / "Reference" / "screen.png"
    if not shell_path.is_file():
        raise FileNotFoundError(f"Photoshop UI shell asset is missing: {shell_path}")
    shell = Image.open(shell_path).convert("RGBA").resize(
        output_size, Image.Resampling.LANCZOS
    )

    scale_x = output_size[0] / _REFERENCE_SIZE[0]
    scale_y = output_size[1] / _REFERENCE_SIZE[1]
    document_rect = tuple(
        round(value * (scale_x if index % 2 == 0 else scale_y))
        for index, value in enumerate(_DOCUMENT_RECT)
    )
    left, top, right, bottom = document_rect
    canvas_draw = ImageDraw.Draw(shell, "RGBA")
    canvas_draw.rectangle(document_rect, fill=_CANVAS_COLOR)

    target_width = right - left
    target_height = bottom - top
    document_scale = min(target_width / document.width, target_height / document.height)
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
    return shell
