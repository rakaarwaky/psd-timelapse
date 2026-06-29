"""
Module: animator_agent.py

Tujuan:
    Mengimplementasikan logika utama untuk agen Animator dalam orkestrasi AES.
    Bertanggung jawab untuk mengubah rencana animasi (AnimationPlan) menjadi timeline yang dapat dieksekusi (TimelineAggregate),
    serta mengelola perhitungan interpolasi dan easing pada setiap frame.

Masalah:
    Kontrak AnimatorProtocol dalam Taxonomy belum memiliki implementasi konkret di layer Capabilities.
    Hal ini menyebabkan sistem tidak dapat memproses transisi visual dan pergerakan brush secara dinamis.

Solusi:
    Mengimplementasikan kelas `AnimatorAgent` yang memenuhi `AnimatorProtocol`.
    Agen ini menggunakan sub-layer logic untuk menghitung jitter, easing, dan transformasi koordinat,
    serta menyediakan metode factory untuk entitas animator.

Manifest:
    Animator Agent Implementation
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any, Dict

from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import Vector2D
from src.core._01_taxonomy._01_value_objects._09_animation.render_state_value import (
    RenderState,
)
from src.core._01_taxonomy._02_entities._06_animator import AnimatorEntity

if TYPE_CHECKING:
    pass


# === _02_motion ===
from ._02_motion.create_animation_path import create_animation_path

# === _03_generators ===
from ._03_generators.create_animator import create_animator
from ._03_generators.create_brush_tool_for_layer import create_brush_tool_for_layer
from ._03_generators.generate_reveal_mask import generate_reveal_mask


def _AnimatorAgent____init__(self, *args, **kwargs):
    self.infra = None
    self.capability_deps = None


def _AnimatorAgent__wire(self, infra: Any, capability_deps: Any = None) -> None:
    """Inject dependencies (Synchronous for backward compatibility)."""
    self.infra = infra
    self.capability_deps = capability_deps


async def _AnimatorAgent__orchestrate(
    self, infra: Any, capability_deps: Any = None
) -> Dict[str, Any]:
    """Async orchestration entry point."""
    self.wire(infra, capability_deps)
    return {"animator": self}


def _AnimatorAgent__create_animator(self, *args, **kwargs) -> AnimatorEntity:
    """Tujuan: Membuat instance AnimatorEntity baru."""
    return create_animator(*args, **kwargs)


def _AnimatorAgent__create_animation_path(self, *args, **kwargs) -> Any:
    """Tujuan: Membuat jalur gerakan (path) untuk animasi."""
    return create_animation_path(*args, **kwargs)


def _AnimatorAgent__create_brush_tool_for_layer(self, *args, **kwargs) -> Any:
    """Tujuan: Memasangkan tool brush ke layer tertentu."""
    return create_brush_tool_for_layer(*args, **kwargs)


def _AnimatorAgent__generate_reveal_mask(self, *args, **kwargs) -> Any:
    """Tujuan: Membuat mask untuk efek reveal."""
    return generate_reveal_mask(*args, **kwargs)


def _AnimatorAgent__apply_animation(
    self, layer: Any, action: Any, progress: float
) -> RenderState:
    """
    Tujuan: Menghitung RenderState layer pada titik waktu (progress) tertentu.
    Solusi: Mengambil parameter aksi, menerapkan kurva easing, dan menghasilkan output transformasi.
    """
    from src.core._02_capabilities._02_animator import _04_logic as logic
    from src.core._02_capabilities._02_animator.animator_protocol import RenderState

    base_pos = Vector2D(
        layer.center.x if hasattr(layer, "center") and layer.center else 0.0,
        layer.center.y if hasattr(layer, "center") and layer.center else 0.0,
    )
    target_pos = (
        action.target_position if getattr(action, "target_position", None) else base_pos
    )
    target_op = getattr(action, "target_opacity", 1.0)
    if target_op is None:
        target_op = 1.0

    new_pos = logic.interpolate_linear(base_pos, target_pos, progress)
    new_op = 1.0 + (target_op - 1.0) * progress

    return RenderState(
        layer_id=getattr(layer, "id", "unknown"),
        position=new_pos,
        opacity=new_op,
        visible=getattr(layer, "visible", True),
        z_index=getattr(layer, "z_index", 0),
    )


def _AnimatorAgent__calculate_timeline(
    self, plan: Any, world_id: Any, validate_causality: bool = True
) -> Any:
    """
    Tujuan: Mengonversi rencana naratif (Plan) menjadi struktur data Timeline.
    Masalah: Perlu sinkronisasi antara durasi antar layer dan urutan aksi.
    Solusi: Iterasi melalui aksi dalam plan dan memvalidasi kausalitas waktu jika diminta.
    """
    from src.core._02_capabilities._02_animator._04_logic.calculate_timeline import (
        calculate_timeline as _calc,
    )
    from src.core._02_capabilities._05_system import notify_progress

    notify_progress("animator_agent", 0.0, "Calculating timeline for animation plan...")
    result = _calc(plan, world_id, validate_causality)
    notify_progress("animator_agent", 1.0, "Timeline calculation completed")
    return result


def AnimatorAgent(*args, **kwargs):
    """Factory compatibility wrapper replacing class `AnimatorAgent`."""
    _obj = SimpleNamespace(_capability_name="AnimatorAgent")
    setattr(_obj, "wire", MethodType(_AnimatorAgent__wire, _obj))
    setattr(_obj, "create_animator", MethodType(_AnimatorAgent__create_animator, _obj))
    setattr(
        _obj,
        "create_animation_path",
        MethodType(_AnimatorAgent__create_animation_path, _obj),
    )
    setattr(
        _obj,
        "create_brush_tool_for_layer",
        MethodType(_AnimatorAgent__create_brush_tool_for_layer, _obj),
    )
    setattr(
        _obj,
        "generate_reveal_mask",
        MethodType(_AnimatorAgent__generate_reveal_mask, _obj),
    )
    setattr(_obj, "apply_animation", MethodType(_AnimatorAgent__apply_animation, _obj))
    setattr(
        _obj, "calculate_timeline", MethodType(_AnimatorAgent__calculate_timeline, _obj)
    )
    setattr(_obj, "orchestrate", MethodType(_AnimatorAgent__orchestrate, _obj))
    _AnimatorAgent____init__(_obj, *args, **kwargs)
    return _obj
