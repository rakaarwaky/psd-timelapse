"""
Module: Factory_ProducerEngine.py

Tujuan:
    Factory untuk ProducerEngine (High-level Engine).

Masalah:
    Dibutuhkan abstraksi tingkat tinggi yang menggabungkan banyak capability untuk alur kerja produksi video.

Solusi:
    Menginstansiasi ProducerEngine dengan menyertakan semua port dan factory pendukung yang diperlukan.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict

from src.core._02_capabilities._05_system._03_factories import AbstractFactory
from src.infrastructure._03_external._02_compositor import (
    Backend_Pillow,
    Backend_Gpu,
    CompositorBackend,
)
from src.infrastructure._03_external._01_render import RenderStrategy

if TYPE_CHECKING:
    # Avoid circular imports for typing only
    pass


@dataclass
class ProducerEngine:
    """Engine utama untuk memproduksi konten"""

    render_strategy: RenderStrategy
    compositor_backend: CompositorBackend
    animator: Any  # Animator instance
    config: Dict[str, Any]

    def execute(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a production job"""
        print(f"[ProducerEngine] Memulai job: {job_data['job_id']}")

        # 1. Render fase
        result = self.render_strategy.render(job_data)

        # 2. Composite fase
        composite_result = self.compositor_backend.composite(result)

        # 3. Animate fase
        # Mocked animator call for this factory demo
        animation_result = {"animated": True, "source": composite_result}
        if hasattr(self.animator, "animate"):
            animation_result = self.animator.animate(composite_result)

        return {
            "job_id": job_data["job_id"],
            "status": "completed",
            "result": animation_result,
        }


class ProducerEngineFactory(AbstractFactory):
    """Factory untuk merakit ProducerEngine dengan semua dependensinya"""

    def create(self, config: Dict[str, Any]) -> ProducerEngine:
        print("[ProducerEngineFactory] Merakit ProducerEngine...")

        # 1. Pilih strategy berdasarkan config
        render_strategy = self._create_render_strategy(config)

        # 2. Buat compositor backend
        compositor_backend = self._create_compositor_backend(config)

        # 3. Buat animator
        animator = self._create_animator(config)

        # 4. Assembly ProducerEngine
        engine = ProducerEngine(
            render_strategy=render_strategy,
            compositor_backend=compositor_backend,
            animator=animator,
            config=config,
        )

        print("[ProducerEngineFactory] ProducerEngine selesai dirakit")
        return engine

    def _create_render_strategy(self, config: Dict[str, Any]) -> RenderStrategy:
        """Factory method untuk render strategy"""
        from src.infrastructure._03_external._01_render.Strategy_Render_CPU import (
            Strategy_Render_CPU,
        )
        from src.infrastructure._03_external._01_render.Strategy_Render_GPU import (
            Strategy_Render_GPU,
        )

        use_gpu = config.get("use_gpu", False)

        if use_gpu and self._check_gpu_available():
            print("[ProducerEngineFactory] Menggunakan GPU Render Strategy")
            return Strategy_Render_GPU()
        else:
            print("[ProducerEngineFactory] Menggunakan CPU Render Strategy")
            return Strategy_Render_CPU()

    def _create_compositor_backend(self, config: Dict[str, Any]) -> CompositorBackend:
        """Factory method untuk compositor backend"""
        # Imports handled at top or lazy loaded

        use_gpu = config.get("use_gpu", False)

        if use_gpu and self._check_gpu_available():
            print("[ProducerEngineFactory] Menggunakan GPU Compositor Backend")
            return Backend_Gpu()
        else:
            print("[ProducerEngineFactory] Menggunakan CPU Compositor Backend")
            return Backend_Pillow()

    def _create_animator(self, config: Dict[str, Any]) -> Any:
        """Factory method untuk animator"""

        # Mocked for now as per prompt request doesn't provide AnimatorFactory implementation details
        # just the call to it.
        class MockAnimator:
            def animate(self, data):
                print("[MockAnimator] Animating...")
                return {"status": "animated"}

        return MockAnimator()

        # from src.core._02_capabilities._02_animator.factories import AnimatorFactory
        # animator_factory = AnimatorFactory()
        # return animator_factory.create(config)

    def _check_gpu_available(self) -> bool:
        """Check if GPU is available"""
        try:
            import cupy

            return True
        except ImportError:
            return False
