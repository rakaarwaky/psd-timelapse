"""
Module: plan_render_pass.py

Tujuan:
    Mendefinisikan tahap render pass yang eksplisit untuk pipeline.

Masalah:
    Penentuan pass masih implisit per strategy class tanpa
    acuan enum domain yang menentukan urutan eksekusi.

Solusi:
    RenderPassPlanner memakai PipelinePassType taxonomy sebagai
    acuan orkestrasi pass dan menyediakan sorting serta GPU hint.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    PipelinePassType,
)
from src.core._02_capabilities._05_system.system_protocol import to_dto_list


def plan_pass_order(
    requested_passes: list[PipelinePassType],
) -> list[PipelinePassType]:
    """
    Urutkan render passes berdasarkan priority taxonomy.
    Lower priority number → execute first.
    """
    return PipelinePassType.sorted_passes(requested_passes)


def get_gpu_passes(
    passes: list[PipelinePassType],
) -> list[PipelinePassType]:
    """Filter pass yang memerlukan GPU acceleration."""
    return [p for p in passes if p.requires_gpu]


def describe_pipeline(
    passes: list[PipelinePassType],
) -> list[dict]:
    """Hasilkan deskripsi pipeline untuk logging/debugging."""
    ordered = plan_pass_order(passes)
    return to_dto_list(ordered)


def default_pipeline() -> list[PipelinePassType]:
    """Pipeline render default: pre → standard → composite → post."""
    return [
        PipelinePassType.PRE_PROCESS,
        PipelinePassType.STANDARD,
        PipelinePassType.COMPOSITE,
        PipelinePassType.POST_PROCESS,
    ]


__all__ = [
    "plan_pass_order",
    "get_gpu_passes",
    "describe_pipeline",
    "default_pipeline",
]
