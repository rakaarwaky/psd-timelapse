from dataclasses import dataclass
from typing import Final

from modules.shared.src.compositor.taxonomy_scene_camera_vo import Vector3

_CANONICAL_ANIMATOR_WIDTH: Final = 1920.0
_CANONICAL_ANIMATOR_HEIGHT: Final = 1080.0
_DOCUMENT_LEFT_RATIO: Final = 0.10
_DOCUMENT_RIGHT_RATIO: Final = 0.90
_DOCUMENT_TOP_RATIO: Final = 0.135
_LAYERS_PANEL_WIDTH_RATIO: Final = 0.52
_MIN_LAYERS_PANEL_HEIGHT: Final = 420.0


@dataclass(frozen=True)
class CanvasRect:
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


@dataclass(frozen=True)
class CanvasMapping:
    """Shared 9:16 mapping for extracted layers, UI, camera, and overlays."""

    output_size: tuple[int, int]
    scene_size: tuple[int, int]
    scene_origin: tuple[int, int]
    document_rect: CanvasRect

    @classmethod
    def from_scene_bounds(
        cls,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
    ) -> "CanvasMapping":
        width, height = output_size
        panel_height = max(_MIN_LAYERS_PANEL_HEIGHT, width * _LAYERS_PANEL_WIDTH_RATIO)
        return cls(
            output_size=output_size,
            scene_size=scene_size,
            scene_origin=scene_origin,
            document_rect=CanvasRect(
                left=width * _DOCUMENT_LEFT_RATIO,
                top=height * _DOCUMENT_TOP_RATIO,
                right=width * _DOCUMENT_RIGHT_RATIO,
                bottom=height - panel_height,
            ),
        )

    @property
    def output_width(self) -> int:
        return self.output_size[0]

    @property
    def output_height(self) -> int:
        return self.output_size[1]

    @property
    def ui_scale(self) -> float:
        scene_width, scene_height = self.scene_size
        aspect = self.output_width / self.output_height
        visible_height = max(scene_height, scene_width / aspect)
        return visible_height / self.output_height

    @property
    def scene_fit_scale(self) -> float:
        scene_width, scene_height = self.scene_size
        return min(
            self.document_rect.width * self.ui_scale / max(scene_width, 1),
            self.document_rect.height * self.ui_scale / max(scene_height, 1),
        ) * 0.92

    @property
    def canvas_scale(self) -> float:
        return self.ui_scale

    def animator_delta(self, x: float, y: float) -> tuple[float, float]:
        scene_width, scene_height = self.scene_size
        return (
            (x - _CANONICAL_ANIMATOR_WIDTH / 2.0) * scene_width / _CANONICAL_ANIMATOR_WIDTH,
            (y - _CANONICAL_ANIMATOR_HEIGHT / 2.0) * scene_height / _CANONICAL_ANIMATOR_HEIGHT,
        )

    def scene_to_output(self, point: tuple[float, float]) -> tuple[float, float]:
        origin_x, origin_y = self.scene_origin
        scene_width, scene_height = self.scene_size
        return (
            self.document_rect.left + (point[0] - origin_x) / max(scene_width, 1) * self.document_rect.width,
            self.document_rect.top + (point[1] - origin_y) / max(scene_height, 1) * self.document_rect.height,
        )

    def output_to_scene(self, point: tuple[float, float]) -> Vector3:
        origin_x, origin_y = self.scene_origin
        return Vector3(
            origin_x + (point[0] - self.document_rect.left) / max(self.document_rect.width, 1.0) * self.scene_size[0],
            origin_y + (point[1] - self.document_rect.top) / max(self.document_rect.height, 1.0) * self.scene_size[1],
            0.0,
        )

    def scene_to_world(self, point: tuple[float, float]) -> Vector3:
        scene_width, scene_height = self.scene_size
        origin_x, origin_y = self.scene_origin
        return Vector3(
            (point[0] - origin_x - scene_width / 2.0) * self.scene_fit_scale,
            (scene_height / 2.0 - (point[1] - origin_y)) * self.scene_fit_scale,
            0.0,
        )

    def clip_bounds_world(self) -> tuple[float, float, float, float]:
        return (
            (self.document_rect.left - self.output_width / 2.0) * self.ui_scale,
            (self.output_height / 2.0 - self.document_rect.bottom) * self.ui_scale,
            (self.document_rect.right - self.output_width / 2.0) * self.ui_scale,
            (self.output_height / 2.0 - self.document_rect.top) * self.ui_scale,
        )


__all__ = ["CanvasMapping", "CanvasRect"]
