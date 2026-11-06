"""Single agent orchestrator for the active Scripting main stream."""

from collections.abc import Callable, Mapping
from typing import cast

from modules.shared.src.common.taxonomy_common_vo import FrameRate, Rect2D
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.scripting.contract_layer_classifier_protocol import (
    ILayerClassifierProtocol,
)
from modules.shared.src.scripting.utility_scripting_classification import (
    any_animated,
    count_animated,
)
from modules.shared.src.scripting.contract_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.shared.src.scripting.contract_psd_reader_protocol import IPsdInputProtocol
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_scripting_protocol import (
    ScriptingCapabilitySeamProtocol,
)
from modules.shared.src.scripting.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    INTRO_DURATION,
    INTRO_ZOOM_DURATION,
    OUTRO_DURATION,
)
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ClassificationResult,
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
    TimelineAction,
    TimelineConfigVO,
)

_StageProgressCallback = Callable[[str], None]


class ScriptingOrchestrator(ScriptingAggregate, ScriptingCapabilitySeamProtocol):
    """Coordinate the only supported PSD-to-manifest Scripting pipeline."""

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

    def execute(self, request: ScriptingRequestVO) -> ScriptingResponseVO:
        """Dispatch one requested Scripting verb and return its envelope."""
        op = request.operation
        if op is ScriptingOperationVO.PARSE_PSD:
            layers = self.parse_psd(
                cast(PsdFilePathVO, request.psd_path), request.config
            )
            return ScriptingResponseVO(operation=op, layers=layers)
        if op is ScriptingOperationVO.VALIDATE_PSD:
            info = self.validate_psd(cast(PsdFilePathVO, request.psd_path))
            return ScriptingResponseVO(operation=op, psd_info=info)
        if op is ScriptingOperationVO.CLASSIFY_LAYERS:
            classifications = self.classify_layers(cast(list[LayerVO], request.layers))
            return ScriptingResponseVO(operation=op, classifications=classifications)
        if op is ScriptingOperationVO.GENERATE_TIMELINE:
            timeline = self.generate_timeline(
                cast(list[LayerVO], request.layers), request.config
            )
            return ScriptingResponseVO(operation=op, timeline=timeline)
        if op is ScriptingOperationVO.GENERATE_MANIFEST:
            manifest_path = self.generate_manifest(
                cast(TimelineEntity, request.timeline),
                cast(Mapping[str, Rect2D], request.layer_bounds),
                request.output_path,
                cast(PsdFilePathVO, request.psd_path),
            )
            return ScriptingResponseVO(operation=op, manifest_path=manifest_path)
        # ORCHESTRATE (default)
        orch_path = self.orchestrate(
            cast(PsdFilePathVO, request.psd_path),
            request.config,
            request.output_path,
            cast(_StageProgressCallback, request.stage_progress),
        )
        return ScriptingResponseVO(operation=op, manifest_path=orch_path)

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
        return (
            motion if motion in {"horizontal", "vertical", "diagonal"} else "vertical"
        )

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
        # The intro before the first reveal: a still beat (INTRO_DURATION)
        # followed by the camera's zoom-in glide into the first shot
        # (INTRO_ZOOM_DURATION).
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
            # Shot-transition hold (FR-SCRIPTING-003): keep the finished design on screen
            # before the camera moves to the next shot. Only between two
            # animated layers — the final reveal runs into the end-of-video
            # zoom-out, and a 0.0 config restores contiguous sequencing.
            if duration > 0.0 and animated_remaining > 0:
                current_time += max(0.0, resolved_config.hold_after_reveal)

        # A timeline with no reveal at all (a background-only PSD, per the
        # 2026-09-15 owner ruling) still holds the background for the intro
        # duration, so downstream stages get a positive frame count instead
        # of an empty manifest. An animated timeline closes with the outro
        # hold: after the final zoom-out the finished frame stays on screen
        # for OUTRO_DURATION so viewers can take the result in.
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
    ) -> ManifestPathVO:
        """Serialize one timeline manifest for Animator."""
        resolved_psd_path = psd_path.value if psd_path is not None else None
        manifest = self._manifest_writer.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            fps=FrameRate(fps=timeline.frame_rate),
            layer_names=layer_names,
            layer_visibility=layer_visibility,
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
        return self.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            output_path=output_path,
            psd_path=file_path,
            layer_names=layer_names,
            layer_visibility=layer_visibility,
        )
