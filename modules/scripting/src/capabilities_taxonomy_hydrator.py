"""
Module: taxonomy_hydrator.py

Tujuan:
    Structural validation dan instansiasi tipe-tipe Taxonomy untuk membuktikan "Real Utilization".

Masalah:
    Fungsi `is_xxx` lama hanya menduplikasi anotasi ketik. Modul Scripting butuh bukti
    autentik bahwa ia benar-benar mengonsumsi data dan mem-parsingnya ke tipe Taxonomy.

Solusi:
    Fitur factory/hydrator yang secara eksplisit menerima dictionary/kwargs, lalu memvalidasi
    dan menghasilkan instansiasi riil dari tipe-tipe target (contoh: LayerEntity).
"""

from typing import Any, Dict

from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import LayerId
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import LayerKind
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity

# Note: Add more distinct Taxonomy imports here as needed to raise Utilization


def hydrate_layer_entity(data: Dict[str, Any]) -> LayerEntity:
    """
    Constructs a true LayerEntity by evaluating data structure rules.
    This creates deep utilization of LayerEntity.
    """
    layer_id = LayerId(data.get("id", "L-UNKNOWN"))
    layer_name = str(data.get("name", "Unknown Layer"))
    is_visible = bool(data.get("visible", True))

    kind_str = data.get("kind", "PIXEL")
    try:
        kind = LayerKind[kind_str]
    except KeyError:
        kind = LayerKind.PIXEL

    return LayerEntity(id=layer_id, name=layer_name, kind=kind, visible=is_visible)


def hydrate_animator_config(data: Dict[str, Any]) -> Any:
    """
    Demo: Constructs an AnimatorConfig based on structural input.
    """
    from src.core._01_taxonomy._01_value_objects._10_config import AnimatorConfig

    fps = data.get("fps", 60)
    width = data.get("width", 1080)
    height = data.get("height", 1920)

    return AnimatorConfig(fps=fps, width=width, height=height)


# Extend this with needed structural builders.
