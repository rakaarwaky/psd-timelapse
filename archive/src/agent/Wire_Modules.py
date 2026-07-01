"""
Module: src/bootstrap/_01_development/_01_wiring/Wire_Modules.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from __future__ import annotations

from typing import Any, Optional

from src.bootstrap._00_foundation import InfrastructureContainer


def wire_modules(
    infra: Optional[InfrastructureContainer] = None,
    animator: Any = None,
    compositor: Any = None,
    layout: Any = None,
    script: Any = None,
    pipeline: Any = None,
) -> dict[str, Any]:
    """
    Wire domain modules together and inject infrastructure.

    Args:
        infra: Initialized infrastructure container (Foundation)
        animator: Animator module instance
        compositor: Compositor module instance
        layout: Layout Manager instance
        script: Script Director instance
        pipeline: Pipeline manager instance

    Returns:
        Dict of wired module connections.
    """
    # Inject Logger and Config if infrastructure is provided
    if infra:
        # Example: Inject logger into modules if they support set_logger
        # if hasattr(animator, "set_logger"):
        #     animator.set_logger(infra.logger)
        pass

    return {
        "infra": infra,
        "animator": animator,
        "compositor": compositor,
        "layout": layout,
        "script": script,
        "pipeline": pipeline,
        # External Services
        "email_service": infra.services.get("email_service") if infra else None,
        "video_port": infra.services.get("video_port") if infra else None,
        "storage_port": infra.services.get("storage_port") if infra else None,
        "psd_reader": infra.services.get("psd_reader") if infra else None,
        "image_lib": infra.services.get("image_lib") if infra else None,
    }
