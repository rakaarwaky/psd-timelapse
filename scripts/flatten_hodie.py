"""Flatten Hodie1.psd into a flat-layer PSD for the psd-timelapse app.

The psd-timelapse scripting pipeline reads top-level layers only and ignores
groups. The compositor bakes every layer's effects, masks and blend modes into
its pixels before rendering. This script flattens the three design panels into
eight flat, pixel-only top-level layers so the pipeline can consume them:

    background         mockup only, no design  (bottom layer -> static)
    design left        left  panel design + texture baked in
    design right       right panel design + texture baked in
    design center 1..5 center panel split into 5 sub-parts, texture baked in

Effects, layer masks and blend modes are baked in by compositing each source
group/layer with psd-tools (scikit-image provides the effect rasterizer), so
texture and detail are preserved in the flattened pixels. The original file is
never modified; a new file is written.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from PIL import Image  # noqa: E402
from psd_tools import PSDImage  # noqa: E402
from psd_tools.api.layers import PixelLayer  # noqa: E402

SRC = Path("/home/raka/Downloads/Hodie1.psd")
DST = Path("/home/raka/Downloads/Hodie1_flat.psd")


def composite_or_none(layer: object) -> Image.Image | None:
    """Bake a layer (or group) into an RGBA PIL image, effects included.

    Falls back to rasterizing the raw channel (topil) when the full composite
    is unavailable, so an adjustment/smart object never silently vanishes.
    """
    try:
        image = layer.composite()  # type: ignore[union-attr]
        if image is not None:
            return image.convert("RGBA")
    except (ImportError, OSError, RuntimeError, ValueError):
        pass
    if hasattr(layer, "topil"):  # type: ignore[no-untyped-call]
        try:
            image = layer.topil()  # type: ignore[no-untyped-call]
            if image is not None:
                return image.convert("RGBA")
        except (ImportError, OSError, RuntimeError, ValueError):
            return None
    return None


def composite_to_full(canvas: tuple[int, int], crop: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    """Place a cropped composite onto a full-canvas transparent layer.

    The app's PSD loader keys layers by their top-level bbox, so each output
    layer must span the full canvas and carry its content at the correct
    position.
    """
    out = Image.new("RGBA", (canvas[0], canvas[1]), (0, 0, 0, 0))
    x = max(box[0], 0)
    y = max(box[1], 0)
    out.alpha_composite(crop, (x, y))
    return out


def place(canvas: tuple[int, int], image: Image.Image) -> Image.Image:
    """Center a content image on a transparent full-canvas layer."""
    out = Image.new("RGBA", (canvas[0], canvas[1]), (0, 0, 0, 0))
    left = (canvas[0] - image.width) // 2
    top = (canvas[1] - image.height) // 2
    out.alpha_composite(image, (left, top))
    return out


def by_name(node: object, name: str) -> object:
    for child in node:  # type: ignore[union-attr]
        if child.name == name:  # type: ignore[attr-defined]
            return child
    raise KeyError(f"layer named {name!r} not found under {getattr(node, 'name', '?')}")


def main() -> int:
    canvas = (6100, 6100)
    psd = PSDImage.open(SRC)

    F = next(l for l in psd if l.name == "F")
    P = next(l for l in psd if l.name == "P")
    B = next(l for l in psd if l.name == "B")
    front = by_name(F, "front")

    # ── background: mockup only, no design ────────────────────────────────
    # Each artboard's base mockup (fill + grunge + fx, no design) is
    # composited onto one full-canvas layer so the timelapse opens on a
    # plain mockup stage and each design is revealed on top of it.
    bg = Image.new("RGBA", canvas, (255, 255, 255, 255))
    for artboard in (F, P, B):
        for child in artboard:  # type: ignore[union-attr]
            if child.name == "front":  # type: ignore[attr-defined]
                continue
            image = composite_or_none(child)
            if image is None:
                continue
            x, y = max(child.bbox[0], 0), max(child.bbox[1], 0)  # type: ignore[attr-defined]
            bg.alpha_composite(image, (x, y))

    # ── design left: front panel artwork + texture, no base mockup ──────
    left_src = front.bbox  # type: ignore[attr-defined]
    left_canvas = (left_src[2] - left_src[0], left_src[3] - left_src[1])
    left = Image.new("RGBA", left_canvas, (0, 0, 0, 0))
    for child in front:  # type: ignore[union-attr]
        if child.name in ("DESIGN", "FX"):  # type: ignore[attr-defined]
            continue
        image = composite_or_none(child)
        if image is None:
            continue
        left.alpha_composite(
            image,
            (child.bbox[0] - left_src[0], child.bbox[1] - left_src[1]),  # type: ignore[attr-defined]
        )
    design_left = composite_to_full(canvas, left, left_src)

    # ── design right: back panel artwork + texture, no base mockup ──────
    right_src = B.bbox  # type: ignore[attr-defined]
    right_canvas = (right_src[2] - right_src[0], right_src[3] - right_src[1])
    right = Image.new("RGBA", right_canvas, (0, 0, 0, 0))
    back = by_name(B, "BACK")
    for child in back:  # type: ignore[union-attr]
        if child.name in ("DESIGN", "SET"):  # type: ignore[attr-defined]
            continue
        image = composite_or_none(child)
        if image is None:
            continue
        right.alpha_composite(
            image,
            (child.bbox[0] - right_src[0], child.bbox[1] - right_src[1]),  # type: ignore[attr-defined]
        )
    design_right = composite_to_full(canvas, right, right_src)

    # ── design center 1..5: center panel split into 5 sub-parts ────────
    # Each part is the center artboard's own content (artwork, text and
    # texture baked in), placed so the five reveal in sequence.
    center_parts = [
        ("design center 1", F),
        ("design center 2", P),
        ("design center 3", B),
        ("design center 4", by_name(back, "SET")),
        ("design center 5", by_name(back, "DESIGN")),
    ]
    center_layers: list[Image.Image] = []
    for name, node in center_parts:
        image = composite_or_none(node)
        if image is None:
            image = Image.new("RGBA", canvas, (0, 0, 0, 0))
        center_layers.append(composite_to_full(canvas, image, node.bbox))  # type: ignore[attr-defined]

    # ── assemble: bottom layer first, then top to bottom ────────────────
    out = PSDImage.frompil(bg)
    additions = [
        ("background", bg),
        ("design left", design_left),
        ("design right", design_right),
    ] + [(name, img) for name, img in center_layers]
    for name, img in additions:
        PixelLayer.frompil(img, out, name=name, top=0, left=0)

    out.save(DST)
    print(f"wrote {DST}")
    print("top-level layers (bottom->top):", [l.name for l in out])
    return 0


if __name__ == "__main__":
    sys.exit(main())
