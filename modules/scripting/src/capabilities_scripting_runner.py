"""Scripting capability implementing the IScriptingProtocol seam.

Owns the per-stage verb implementations (parse, validate, classify,
timeline, manifest, orchestrate) that the agent's ``execute`` dispatch
arm delegates to. The agent keeps only the aggregate surface (AES402
single-entry-point) and injects this capability's protocol.
"""

from collections.abc import Callable, Mapping

from modules.scripting.src.contract_layer_classifier_protocol import (
    ILayerClassifierProtocol,
)
from modules.scripting.src.contract_psd_reader_protocol import IPsdInputProtocol
from modules.scripting.src.contract_scripting_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.scripting.src.contract_scripting_protocol import (
    IScriptingProtocol,
)
from modules.scripting.src.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)
from modules.scripting.src.taxonomy_scripting_constant import (
    INTRO_DURATION,
    INTRO_ZOOM_DURATION,
    OUTRO_DURATION,
)
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_error import PsdValidationError
from modules.scripting.src.taxonomy_scripting_vo import (
    ClassificationResult,
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    TimelineAction,
    TimelineConfigVO,
)
from modules.scripting.src.utility_scripting_classification import (
    any_animated,
    count_animated,
)
from modules.shared.src.taxonomy_common_vo import FrameRate, Rect2D
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO

_StageProgressCallback = Callable[[str], None]


# ─── Block 1: Module Declaration ───
class ScriptingCapability(IScriptingProtocol):
    """Per-stage Scripting verbs: parse, classify, sequence, manifest."""

    def __init__(
        self,
        psd_adapter: IPsdInputProtocol,
        layer_classifier: ILayerClassifierProtocol,
        timeline_calculator: ITimelineCalculatorProtocol,
        manifest_writer: IManifestWriterProtocol,
    ) -> None:
        self._psd_adapter = psd_adapter
        self._layer_classifier = layer_classifier
        self._timeline_calculator = timeline_calculator
        self._manifest_writer = manifest_writer

    # ─── Block 2: Module Contract ───

    def parse_psd(
        self, file_path: PsdFilePathVO, options: TimelineConfigVO | None = None
    ) -> list[LayerVO]:
        """Read the ordered top-level layers from one PSD."""
        del options
        return list(self._psd_adapter.load_psd_for_input(file_path))

    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate the input path and return PSD metadata before planning."""
        self._psd_adapter.validate_psd(file_path)
        info = self._psd_adapter.get_psd_info(file_path)
        if not info.has_layers:
            raise PsdValidationError(
                f"PSD contains no usable layers: {file_path.value}"
            )
        return info

    def _source_direction_for_layer(
        self, layer: LayerVO, axis: str, previous: str | None
    ) -> str:
        """Delegate source-direction resolution to the classifier capability."""
        return self._layer_classifier.resolve_source_direction(layer, axis, previous)

    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        """Classify ordered layers and attach deterministic semantic directions."""
        last_source: dict[str, str] = {}
        results: list[LayerClassificationVO] = []
        for layer in layers:
            classification: ClassificationResult = (
                self._layer_classifier.classify_layer(layer)
            )
            if classification.reveal_style.value == "none":
                results.append(self._empty_direction_result(classification))
                continue

            motion = classification.motion or "vertical"
            axis = self._axis_for_motion(motion)
            source_direction = self._resolve_source_direction(
                classification, layer, axis, last_source
            )
            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    motion=motion,
                    source_direction=source_direction,
                )
            )
        return results

    @staticmethod
    def _empty_direction_result(
        classification: ClassificationResult,
    ) -> LayerClassificationVO:
        """Build a classification result without any directional metadata."""
        return LayerClassificationVO(
            category=classification.category,
            reveal_style=classification.reveal_style,
            reason=classification.reason,
            motion="",
            source_direction="",
        )

    @staticmethod
    def _axis_for_motion(motion: str) -> str:
        """Normalize a motion label into one of the supported axes."""
        return motion if motion in {"horizontal", "vertical", "diagonal"} else "vertical"

    def _resolve_source_direction(
        self,
        classification: ClassificationResult,
        layer: LayerVO,
        axis: str,
        last_source: dict[str, str],
    ) -> str:
        """Resolve and remember the source direction for one layer axis."""
        previous = last_source.get(axis)
        source_direction = (
            classification.source_direction
            or self._source_direction_for_layer(layer, axis, previous)
        )
        last_source[axis] = source_direction
        return source_direction

    @staticmethod
    def _canonical_layer_id(layer: LayerVO) -> str:
        """Return a stable string layer identifier for manifest serialization."""
        return str(layer.layer_id.value)

    @staticmethod
    def _canonical_layer_name(layer: LayerVO) -> str:
        """Return a stable display name for manifest serialization."""
        return layer.display_name

    def generate_timeline(
        self, layers: list[LayerVO], config: TimelineConfigVO | None = None
    ) -> TimelineEntity:
        """Build one sequential timeline from ordered layers."""
        resolved_config = config or TimelineConfigVO()
        ordered_layers = sorted(layers, key=lambda layer: layer.z_layer.value)
        classifications = self.classify_layers(ordered_layers)
        actions: list[TimelineAction] = []
        has_animated = any_animated(classifications)
        current_time = INTRO_DURATION + INTRO_ZOOM_DURATION if has_animated else 0.0
        animated_remaining = count_animated(classifications)

        for layer, classification in zip(ordered_layers, classifications):
            duration = 0.0
            clip_duration = 0.0
            if classification.reveal_style.value != "none":
                duration = self._timeline_calculator.calculate_duration(
                    classification.reveal_style
                ).seconds
                clip_duration = self._timeline_calculator.calculate_clip_duration(
                    classification.reveal_style
                ).seconds
                animated_remaining -= 1
            actions.append(
                TimelineAction(
                    layer_id=self._canonical_layer_id(layer),
                    start_time=current_time,
                    duration=duration,
                    reveal_style=classification.reveal_style,
                    motion=classification.motion,
                    source_direction=classification.source_direction,
                    clip_duration=clip_duration,
                )
            )
            current_time += duration + clip_duration
            if duration > 0.0 and animated_remaining > 0:
                current_time += max(0.0, resolved_config.hold_after_reveal)

        total_duration = (
            current_time + OUTRO_DURATION if has_animated else INTRO_DURATION
        )

        return TimelineEntity(
            frame_rate=resolved_config.fps,
            duration=total_duration,
            actions=actions,
        )

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
        layer_names: Mapping[str, str] | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
        layer_blend_modes: Mapping[str, str] | None = None,
        layer_mask_paths: Mapping[str, str] | None = None,
    ) -> ManifestPathVO:
        """Serialize one timeline manifest for Animator."""
        resolved_psd_path = psd_path.value if psd_path is not None else None
        manifest = self._manifest_writer.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            fps=FrameRate(fps=timeline.frame_rate),
            layer_names=layer_names,
            layer_visibility=layer_visibility,
            layer_blend_modes=layer_blend_modes,
            layer_mask_paths=layer_mask_paths,
            psd_path=resolved_psd_path,
        )
        return ManifestPathVO(
            value=self._manifest_writer.create_scripting_manifest(
                manifest,
                output_path,
                psd_path=resolved_psd_path,
            ).value
        )

    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
        output_path: ManifestPathVO | None = None,
        stage_progress: Callable[[str], None] | None = None,
    ) -> ManifestPathVO:
        """Run parse, validation, classification, sequencing, and manifest write."""
        if stage_progress is not None:
            stage_progress("parse")
        self.validate_psd(file_path)
        layers = self.parse_psd(file_path, options)
        if stage_progress is not None:
            stage_progress("classify")
        if stage_progress is not None:
            stage_progress("timeline")
        timeline = self.generate_timeline(layers, options)
        if stage_progress is not None:
            stage_progress("manifest")
        layer_names = {
            self._canonical_layer_id(layer): self._canonical_layer_name(layer)
            for layer in layers
        }
        layer_bounds = {
            self._canonical_layer_id(layer): Rect2D(
                x=layer.bounds.x,
                y=layer.bounds.y,
                width=layer.bounds.width,
                height=layer.bounds.height,
            )
            for layer in layers
        }
        layer_visibility = {
            self._canonical_layer_id(layer): layer.is_visible for layer in layers
        }
        layer_blend_modes = {
            self._canonical_layer_id(layer): layer.blend_mode.value for layer in layers
        }
        layer_mask_paths = {
            self._canonical_layer_id(layer): layer.mask_texture_path
            for layer in layers
            if layer.mask_texture_path is not None
        }
        return self.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            output_path=output_path,
            psd_path=file_path,
            layer_names=layer_names,
            layer_visibility=layer_visibility,
            layer_blend_modes=layer_blend_modes,
            layer_mask_paths=layer_mask_paths,
        )

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "ScriptingCapability()"


__all__ = ["ScriptingCapability"]
