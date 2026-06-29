"""
Module: safe_paste.py

Tujuan:
    Safely paste source onto dest with manual clipping.

Masalah:
    Direct pasting can lead to out-of-bounds errors or transparency mask issues.

Solusi:
    Worker utility that calculates intersections and crops before pasting.
"""

from typing import Any


def safe_paste(
    dest: Any, source: Any, pos: tuple[int, int], image_processor: Any
) -> Any:
    """
    Safely paste source onto dest with manual clipping.
    Prevents 'bad transparency mask' or bounds errors.
    """
    dest_w, dest_h = image_processor.get_size(dest)
    src_w, src_h = image_processor.get_size(source)
    x, y = pos

    # 1. Calculate Intersection
    d_rect = [0, 0, dest_w, dest_h]
    s_rect_dest = [x, y, x + src_w, y + src_h]

    inter_x1 = max(d_rect[0], s_rect_dest[0])
    inter_y1 = max(d_rect[1], s_rect_dest[1])
    inter_x2 = min(d_rect[2], s_rect_dest[2])
    inter_y2 = min(d_rect[3], s_rect_dest[3])

    if inter_x1 >= inter_x2 or inter_y1 >= inter_y2:
        return dest  # No overlap

    # 2. Calculate Source Crop
    crop_x = inter_x1 - x
    crop_y = inter_y1 - y
    crop_w = inter_x2 - inter_x1
    crop_h = inter_y2 - inter_y1

    source_crop = image_processor.crop(
        source, (crop_x, crop_y, crop_x + crop_w, crop_y + crop_h)
    )

    # 3. Paste (Standard Alpha Blend)
    try:
        return image_processor.paste_image(
            dest, source_crop, (inter_x1, inter_y1), use_alpha=True
        )
    except Exception:
        return dest
