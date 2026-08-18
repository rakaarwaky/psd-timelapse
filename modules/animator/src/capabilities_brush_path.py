"""
Purpose: Generates reproducible brush pressure and paths.
"""
from modules.shared.src.animator.taxonomy_animator_constant import NORMALIZED_CENTER_X, NORMALIZED_CENTER_Y, OPACITY_FULL, BRUSH_SIZE_BASE, BRUSH_SIZE_PROGRESS_SCALE
from modules.shared.src.animator.taxonomy_animator_vo import MotionKeyframeVO, BrushKeyframeVO
from modules.shared.src.animator.contract_animate_brush_protocol import AnimateBrushProtocol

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

class BrushPathAnimator(AnimateBrushProtocol):
    @staticmethod
    def generate_brush_path(start_frame: int, end_frame: int) -> tuple[list[MotionKeyframeVO], list[BrushKeyframeVO]]:
        motion_kfs = []
        brush_kfs = []
        x, y = NORMALIZED_CENTER_X, NORMALIZED_CENTER_Y
        duration = max(1, end_frame - start_frame)
        
        for frame in range(start_frame, end_frame + 1):
            progress = (frame - start_frame) / duration
            eased = silk_ease(progress)
            brush_kfs.append(BrushKeyframeVO(
                frame=frame,
                pressure=float(eased),
                size=float(BRUSH_SIZE_BASE + eased * BRUSH_SIZE_PROGRESS_SCALE),
                opacity=OPACITY_FULL
            ))
            motion_kfs.append(MotionKeyframeVO(frame=frame, x=x, y=y, opacity=OPACITY_FULL))
        return motion_kfs, brush_kfs
