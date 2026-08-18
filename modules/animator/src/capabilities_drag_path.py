"""
Purpose: Generates reproducible drag keyframes.
"""
import math
from modules.shared.src.animator.taxonomy_animator_constant import NORMALIZED_CENTER_X, NORMALIZED_CENTER_Y, NORMALIZED_OFFSCREEN_LEFT, NORMALIZED_OFFSCREEN_RIGHT, NORMALIZED_OFFSCREEN_TOP, NORMALIZED_OFFSCREEN_BOTTOM, OPACITY_FULL
from modules.shared.src.animator.taxonomy_animator_vo import MotionKeyframeVO, DragKeyframeVO
from modules.shared.src.animator.contract_drag_path_protocol import DragPathGeneratorProtocol

def _cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
    inverse = 1.0 - t
    return 3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t

def silk_ease(progress: float) -> float:
    clamped = min(max(progress, 0.0), 1.0)
    if clamped <= 0.0: return 0.0
    if clamped >= 1.0: return 1.0
    low, high = 0.0, 1.0
    for _ in range(16):
        midpoint = (low + high) / 2.0
        x = _cubic_bezier_axis(midpoint, 0.45, 0.15)
        if x < clamped: low = midpoint
        else: high = midpoint
    return _cubic_bezier_axis((low + high) / 2.0, 0.05, 1.0)

def apply_drag_arc(start_x: float, start_y: float, target_x: float, target_y: float, progress: float, source: str) -> tuple[float, float]:
    arc_strength = min(0.1, math.hypot(target_x - start_x, target_y - start_y) * 0.1)
    arc = math.sin(math.pi * progress) * arc_strength
    x = start_x + (target_x - start_x) * progress
    y = start_y + (target_y - start_y) * progress
    if source in ("left", "right"): y += arc
    else: x += arc
    return x, y

class DragPathAnimator(DragPathGeneratorProtocol):
    @staticmethod
    def generate_drag_path(source_direction: str, start_frame: int, end_frame: int) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        motion_kfs = []
        drag_kfs = []
        target_x, target_y = NORMALIZED_CENTER_X, NORMALIZED_CENTER_Y
        
        start_x, start_y = target_x, target_y
        if source_direction == "left": start_x = NORMALIZED_OFFSCREEN_LEFT
        elif source_direction == "right": start_x = NORMALIZED_OFFSCREEN_RIGHT
        elif source_direction == "top": start_y = NORMALIZED_OFFSCREEN_TOP
        elif source_direction == "bottom": start_y = NORMALIZED_OFFSCREEN_BOTTOM
        
        duration = max(1, end_frame - start_frame)
        for frame in range(start_frame, end_frame + 1):
            progress = (frame - start_frame) / duration
            eased = silk_ease(progress)
            x, y = apply_drag_arc(start_x, start_y, target_x, target_y, eased, source_direction)
            drag_kfs.append(DragKeyframeVO(frame=frame, x=x, y=y))
            motion_kfs.append(MotionKeyframeVO(frame=frame, x=x, y=y, opacity=OPACITY_FULL))
        return motion_kfs, drag_kfs
