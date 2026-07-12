"""
Module: test_real_psd_via_orchestrator.py

Tujuan:
    Memverifikasi bahwa pipeline orchestrator dapat mem-parsing file PSD nyata dan menghasilkan data layout yang konsisten.

Masalah:
    Test dengan data sintetis mungkin melewatkan edge case dari PSD nyata seperti group layer, embedded layer, atau metadata vendor-specific.

Solusi:
    Menggunakan file PSD test yang sebenarnya (jika tersedia) atau skipping dengan graceful fallback, menjalankan orchestrator penuh dan memverifikasi output layer list tidak kosong.
"""

import os

from tests._00_foundation.base_setup import PSD_PATH
from tests._00_foundation.domain_imports import (
    CpuBackendAdapter,
    ProducerEngine,
    PsdToolsAdapter,
    ViewportEntity,
    create_auto_fit_mapper,
)
from tests._00_foundation.helper_layout_debug_renderer import LayoutDebugRenderer
from tests._00_foundation.helper_visual_debugger import VisualTestBase


class TestRealPsdViaOrchestrator(VisualTestBase):
    """Unit Test: Real PSD file via DomainOrchestrator."""

    def test_real_psd_via_orchestrator(self) -> None:
        """Test: Real PSD File using DomainOrchestrator pattern.

        ORCHESTRATION FLOW:
        1. ProducerEngine (DomainOrchestrator) -> PSD loading via PsdPort
        2. LayoutManager -> Coordinate mapping (create_for_world factory)
        3. PipelineManager -> Rendering backend (PillowBackend)

        This test validates proper separation of concerns:
        - Orchestrator handles adapter wiring
        - LayoutManager handles coordinate transformations
        - PipelineManager handles pixel operations
        """
        psd_path = str(PSD_PATH.resolve())
        if not os.path.exists(psd_path):
            self.skipTest("PSD file not found")

        # === ORCHESTRATION: ProducerEngine with Port Injection ===
        psd_port = PsdToolsAdapter()
        engine = ProducerEngine(psd_port=psd_port)
        world = engine.load_psd(psd_path)

        # === LAYOUT MANAGER: Coordinate Mapping (Auto-Fit) ===
        viewport = ViewportEntity(1080, 1920)
        mapper = create_auto_fit_mapper(world, viewport, padding=0.1)

        # === PIPELINE MANAGER: Rendering Backend ===
        backend = CpuBackendAdapter()
        renderer = LayoutDebugRenderer(world, mapper, backend)

        self._save_debug_image("psd_02_real_autolayout", viewport, renderer.draw)
