"""Contract protocols for the Compositor feature.

One file per member: every protocol class the Compositor boundary publishes
lives here. ``ICompositorProtocol`` is the capability seam (AES402 moves every
per-stage verb off the single-entry-point ``CompositorAggregate.execute`` onto
it, so the concrete orchestrator keeps its dispatch arm delegating to one
interface instead of one method per verb); the remaining classes are the
per-capability seams the orchestrator injects.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
    SceneLayoutVO,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraMotion,
    CameraTimeline,
    CanvasMapping,
    CanvasRect,
    CompositedSceneVO,
    InteractionFrameContext,
    ScreenSpaceTransform,
)
from modules.compositor.src.taxonomy_design_mockup_vo import DesignMockupFrameRequest
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)


@dataclass(frozen=True)
class ManifestPlannerVO:
    """Pre-constructed VO objects the planning capability hands to subsystem calls.

    The orchestrator consumes these pre-converted VOs so it never calls
    ``str()`` on a ``Path`` or constructs ``FilePath``/``PsdFilePathVO``/
    ``ManifestPathVO`` itself (AES405).
    """

    psd_path: PsdFilePathVO
    scripting_manifest_path: ManifestPathVO
    animator_manifest_path: FilePath


class ICameraProjectionProtocol(ABC):
    """Camera projection protocol for compositor."""

    @abstractmethod
    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return a perspective camera state sampled from pan/tilt/zoom keyframes."""

    @abstractmethod
    def world_anchor_for_output_point(
        self,
        output_size: tuple[int, int],
        output_point: tuple[float, float],
        camera: CameraState,
        plane_z: float,
    ) -> Vector3:
        """Return the world point at a layer depth under an output pixel anchor."""

    @abstractmethod
    def plane_scale_for_full_frame(
        self,
        output_size: tuple[int, int],
        camera: CameraState,
        plane_z: float,
        plane_center: Vector3 | None = None,
        margin: float = 1.02,
    ) -> float:
        """Return the scale needed for an output-sized plane to cover the viewport."""

    @abstractmethod
    def compute_frame_camera_state(
        self,
        manifest_layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        scene_scale: float,
        camera_distance: float,
        *,
        timeline: CameraTimeline | None = None,
    ) -> CameraState:
        """Compute the dynamic tracking camera state for a frame.

        ``timeline`` is the scene-scoped animated-layer timeline built once
        per scene and reused across frame samples; omitting it builds the
        timeline for the single call (one-shot/debug callers).
        """


class ICanvasMappingProtocol(ABC):
    @abstractmethod
    def build_canvas_mapping(
        self,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: CanvasRect | None = None,
    ) -> CanvasMapping:
        """Create the shared 9:16 mapping for one compositor run."""


class ICompositorFrameCompositionProtocol(ABC):
    """Build the plane stack that one frame of a composited scene carries."""

    @abstractmethod
    def build_scene_frame(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
    ) -> SceneFrame:
        """Compose the ordered plane stack for one frame descriptor.

        Raises:
            ValueError: a scene field needed to place a plane is unusable.
        """


class ICompositorProtocol(ABC):
    """Per-stage verbs the Compositor aggregate dispatches onto."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""

    @property
    @abstractmethod
    def stage(self) -> PipelineStage:
        """Return the active pipeline stage."""

    @abstractmethod
    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for pipeline stage events."""

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""

    @abstractmethod
    def prepare_scene(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description.

        Raises:
            RunReservationError: another video already holds this reservation.
        """

    @abstractmethod
    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order.

        Holds the one-video run reservation for the lifetime of the generator
        and releases it when the stream is exhausted or closed.

        Raises:
            RunReservationError: another video already holds this reservation.
        """


class ICompositorRunPlanningProtocol(ABC):
    """Reserve the run work layout and validate the manifests it generates."""

    @abstractmethod
    def reserve_run_paths(
        self, source_path: Path, work_dir: Path
    ) -> CompositorRunPathsVO:
        """Create the run's work folders and return every path it writes.

        Raises:
            OSError: the work directory cannot be created.
        """

    @abstractmethod
    def manifest_planner_vo(self, paths: CompositorRunPathsVO) -> ManifestPlannerVO:
        """Return pre-constructed VO objects for the subsystem manifest calls.

        Converts ``Path`` values into taxonomy VOs inside this capability so
        the orchestrator never calls ``str()`` on a ``Path`` or constructs
        VO objects itself (AES405).
        """

    @abstractmethod
    def read_generated_manifests(
        self, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        """Read both manifests and reject incompatible layer structures.

        Raises:
            FileNotFoundError: a planned manifest was never written.
            ValueError: a manifest is not valid JSON.
            TypeError: the manifest layer structures are incompatible.
            KeyError: the animator manifest declares no frame count or FPS.
        """

    @abstractmethod
    def archive_generated_manifests(self, paths: CompositorRunPathsVO) -> None:
        """Copy both generated manifests into this run's archive folder."""

    @abstractmethod
    def validate_frame_timing(
        self, manifests: CompositorManifestsVO
    ) -> CompositorTimingVO:
        """Accept only a positive declared frame count and frame rate.

        Raises:
            ValueError: the declared timeline is not a positive frame count and
                frame rate.
        """


class ICompositorSceneAssemblyProtocol(ABC):
    """Resolve the run-static layout and assemble the scene it composites."""

    @abstractmethod
    def resolve_layout(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        config: PsdToMp4Config,
    ) -> SceneLayoutVO:
        """Resolve scene geometry, mappings, planes, and safe-zone transform.

        Raises:
            ValueError: the extracted layers cannot produce a usable scene space.
        """

    @abstractmethod
    def assemble_scene(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        timing: CompositorTimingVO,
        layout: SceneLayoutVO,
        config: PsdToMp4Config,
    ) -> CompositedSceneVO:
        """Persist the static planes and build the immutable scene value object.

        Raises:
            OSError: a static plane texture cannot be written.
            ValueError: the assembled scene timeline or output size is invalid.
        """


class IDesignMockupProtocol(ABC):
    @abstractmethod
    def infer_scene_space(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Derive scene size and origin from extracted layer bounds."""

    @abstractmethod
    def map_layers(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
    ) -> Sequence[SceneLayer]:
        """Create base scene layers from extracted mockup planes."""

    @abstractmethod
    def adaptive_safe_zone_transform(
        self,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        document_safe_rect: tuple[float, float, float, float],
        document_viewport: tuple[float, float, float, float],
    ) -> ScreenSpaceTransform:
        """Fit the extracted mockup alpha silhouette inside the Photoshop safe area."""

    @abstractmethod
    def generate_design_mockup(
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Build ordered, scaled, anchored, independent design mockup planes for one frame."""

    @abstractmethod
    def load_psd_root_layers(
        self, psd_path: Path
    ) -> dict[str, tuple[tuple[int, int, int, int], object]]:
        """Extract root layers and bounding boxes from a PSD document."""


class IInteractionUIProtocol(ABC):
    @abstractmethod
    def generate_interaction_ui(
        self,
        context: InteractionFrameContext,
        frame_index: int,
    ) -> InteractionSpriteVO:
        """Resolve the cursor/brush sprites and their projected positions."""


class IPhotoshopUIProtocol(ABC):
    """Generate one transparent Photoshop shell frame."""

    @abstractmethod
    def generate_photoshop_ui(
        self,
        layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        frame_index: int,
        output_size: tuple[int, int],
        document_rect: CanvasRect,
        total_frames: int,
    ) -> tuple[Image.Image, Image.Image]:
        """Render one Photoshop shell from compositor layer state.

        Returns ``(shell, rows)``: the static chrome and the per-frame rows
        band.  The caller composites them (CPU: ``alpha_composite``;
        GPU: FBO blit + quad draw).
        """


class IRasterizerProtocol(ABC):
    """Contract for rasterizing one ``SceneFrame`` into an RGBA image."""

    @abstractmethod
    def rasterize(self, scene_frame: SceneFrame) -> Image.Image:
        """Draw every visible plane of ``scene_frame`` onto a transparent canvas."""


__all__ = [
    "ICameraProjectionProtocol",
    "ICanvasMappingProtocol",
    "ICompositorFrameCompositionProtocol",
    "ICompositorProtocol",
    "ICompositorRunPlanningProtocol",
    "ICompositorSceneAssemblyProtocol",
    "IDesignMockupProtocol",
    "IInteractionUIProtocol",
    "IPhotoshopUIProtocol",
    "IRasterizerProtocol",
    "ManifestPlannerVO",
]
