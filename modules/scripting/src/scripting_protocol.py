"""Local scripting protocol re-exports from shared + scripting-local contracts."""

from __future__ import annotations

from .contract_psd_reader_port import PsdInputPort, PsdReaderPort
from .contract_scripting_aggregate import ScriptingAggregate

try:
    from modules.shared.src.scripting.contract_scripting_protocol import (  # type: ignore[import]
        ScriptingAgent,
    )
except Exception:  # pragma: no cover
    ScriptingAgent = None  # type: ignore[misc,assignment]


try:
    from modules.shared.src.scripting.contract_layer_classifier_protocol import (  # type: ignore[import]
        LayerClassifierProtocol,
    )
except Exception:  # pragma: no cover
    LayerClassifierProtocol = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_layer_entity import VisualLayer  # type: ignore[import]
except Exception:  # pragma: no cover
    VisualLayer = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.scripting.taxonomy_scripting_vo import (  # type: ignore[import]
        RevealStyleVO as RevealStyle,
        NarrativePerspective,
        SequencePlan as SequencePlanValue,
        TimelineValue,
        RenderSegmentValue,
        HistoryEntry,
        TransitionValue,
    )
except Exception:  # pragma: no cover
    RevealStyle = None  # type: ignore[misc,assignment]
    NarrativePerspective = None  # type: ignore[misc,assignment]
    SequencePlanValue = None  # type: ignore[misc,assignment]
    TimelineValue = None  # type: ignore[misc,assignment]
    RenderSegmentValue = None  # type: ignore[misc,assignment]
    HistoryEntry = None  # type: ignore[misc,assignment]
    TransitionValue = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.scripting.taxonomy_scripting_temperament import (  # type: ignore[import]
        AlgorithmicTemperament as BaseAlgorithmicTemperament,
        TemperamentStyle as BaseTemperamentProfile,
    )
except Exception:  # pragma: no cover
    BaseAlgorithmicTemperament = None  # type: ignore[misc,assignment]
    BaseTemperamentProfile = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_camera_vo import (  # type: ignore[import]
        WorldCoordinate,
        ZoomLevel,
    )
except Exception:  # pragma: no cover
    WorldCoordinate = None  # type: ignore[misc,assignment]
    ZoomLevel = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_document_entity import DocumentEntity  # type: ignore[import]
except Exception:  # pragma: no cover
    DocumentEntity = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_camera_entity import CameraEntity  # type: ignore[import]
except Exception:  # pragma: no cover
    CameraEntity = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_world_entity import WorldEntity  # type: ignore[import]
except Exception:  # pragma: no cover
    WorldEntity = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.contract_ports import (  # type: ignore[import]
        PsdReaderPort as SharedPsdReaderPort,
    )
except Exception:  # pragma: no cover
    SharedPsdReaderPort = None  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_base_event import (  # type: ignore[import]
        BaseDomainEvent,
        EventPayload,
        EventCategory,
        EventSource,
        EventSeverity,
        ScriptingEventName,
        JobId,
        Filename,
        PhaseName,
        ErrorCode,
        ErrorMessage,
        ActionCount,
        DurationMs,
        LayerCount,
        LayerNameValue,
        DecisionCount,
        Dimensions2D,
    )
except Exception:  # pragma: no cover
    BaseDomainEvent = object  # type: ignore[misc,assignment]
    EventPayload = object  # type: ignore[misc,assignment]
    EventCategory = object  # type: ignore[misc,assignment]
    EventSource = object  # type: ignore[misc,assignment]
    EventSeverity = object  # type: ignore[misc,assignment]
    ScriptingEventName = object  # type: ignore[misc,assignment]
    JobId = str  # type: ignore[misc,assignment]
    Filename = str  # type: ignore[misc,assignment]
    PhaseName = str  # type: ignore[misc,assignment]
    ErrorCode = str  # type: ignore[misc,assignment]
    ErrorMessage = str  # type: ignore[misc,assignment]
    ActionCount = object  # type: ignore[misc,assignment]
    DurationMs = object  # type: ignore[misc,assignment]
    LayerCount = object  # type: ignore[misc,assignment]
    LayerNameValue = str  # type: ignore[misc,assignment]
    DecisionCount = object  # type: ignore[misc,assignment]
    Dimensions2D = object  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_base_entity import BaseEntity  # type: ignore[import]
except Exception:  # pragma: no cover

    class BaseEntity:  # type: ignore[no-redef]
        pass


try:
    from modules.shared.src.common.taxonomy_common_vo import (  # type: ignore[import]
        LayerId,
        Uuid,
        Timestamp,
    )
except Exception:  # pragma: no cover
    LayerId = str  # type: ignore[misc,assignment]
    Uuid = str  # type: ignore[misc,assignment]
    Timestamp = object  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_base_vo import (  # type: ignore[import]
        ContentType,
        ZLayer,
    )
except Exception:  # pragma: no cover
    ContentType = object  # type: ignore[misc,assignment]
    ZLayer = object  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_layer_vo import (  # type: ignore[import]
        LayerName,
        LayerOpacity,
        LayerVisibility,
        LayerConfig,
    )
except Exception:  # pragma: no cover
    LayerName = str  # type: ignore[misc,assignment]
    LayerOpacity = object  # type: ignore[misc,assignment]
    LayerVisibility = object  # type: ignore[misc,assignment]
    LayerConfig = object  # type: ignore[misc,assignment]

try:
    from modules.shared.src.common.taxonomy_camera_vo import (  # type: ignore[import]
        PixelDimension,
    )
except Exception:  # pragma: no cover
    PixelDimension = object  # type: ignore[misc,assignment]

try:
    from modules.shared.src.scripting.taxonomy_scripting_vo import (  # type: ignore[import]
        ProjectKeyVO,
    )
except Exception:  # pragma: no cover

    class ProjectKeyVO:  # type: ignore[no-redef]
        value: str = "PSDTL"


try:
    from modules.shared.src.scripting.contract_scripting_protocol import (  # type: ignore[import]
        TAXONOMY_STATUS,
        TAXONOMY_STATUS_REASON,
        ActionType,
        LayerType,
        WorldAggregate,
        T,
        SequencePlanValue,
        RenderSegmentValue,
        ValidationRuleValue,
        ScriptingProtocol,
        LayerId,
        WorldId,
        TimelineId,
        AssetId,
        Err,
        Ok,
        ResultBox,
        Vector2D,
        Opacity,
        Orientation,
        SpatialDimension,
        AnimationPlan,
        Duration,
        FrameRate,
        Keyframe,
        SequencingStrategy,
        MotionPath,
        EasingFunction,
        AssetType,
        PsdIntegrityConstraints,
        SpecPsdIntegrity,
        PsdFile,
        BasePSDMandate,
        PsdMandate,
        PsdComplianceLevel,
        PsdValidationResult,
        RoleValidationResult,
        CameraType,
        RenderableRequirements,
        SpecRenderable,
        TimelineCapability,
        Classification,
        ClassificationType,
        ClassificationResult,
        ContentType,
        BaseDesignNarrative,
        DesignNarrative,
        HierarchyResult,
        ChangeEntry,
        GuardIntentOverride,
        IntentArbiter,
        LayerClassification,
        MaskSample,
        NarrativeMaskType,
        RevealStrategy,
        NarrativeDecision,
        NarrativePerspective,
        ContextPlanning,
        PlanningStage,
        Timeline,
        BaseRenderSegment,
        BaseTimeline,
        BaseValidationRule,
        ManifestEntry,
        ManifestArtifactType,
        ManifestLevel,
        RenderSegment,
        NarrativeRevelation,
        LayerTransition,
        ValidationRule,
        CompositorManifest,
        LayerManifest,
        ProjectDescriptor,
        ProjectManifest,
        QualityPreset,
        RenderLayerManifest,
        RenderManifest,
        ActorProfile,
        ActorRole,
        EmotionalState,
        ExecutionSubstrate,
        LayerAnalysis,
        PerformanceLogicSpec,
        BasePsychologicalTiming,
        PsychologicalTimingParams,
        ZoomExecutionResult,
        BaseZoomIntent,
        ZoomNarrativePurpose,
        SubstrateCapabilities,
        BaseAlgorithmicTemperament,
        BaseTemperamentProfile,
        Action,
        ActionHint,
        BrushPathType,
        PathDirection,
        SmartAction,
        TimelineAction,
        BRUSH_DURATION,
        DEFAULT_ACTION_DURATION,
        DRAG_DURATION,
        FADE_DURATION,
        HOLD_DURATION,
        INTRO_DURATION,
        OUTRO_DURATION,
        AnimatorConfig,
        EngineState,
        MediaOutputConfig,
        ProducerConfig,
        RenderConfig,
        ScriptDirectorConfig,
        SystemConfig,
        FPS,
        VIDEO_HEIGHT,
        VIDEO_WIDTH,
        RenderLoopContext,
        LayerEntity,
        VisualLayer,
        CameraEntity,
        WorldAggregate,
        WorldEntity,
        CompositorPort,
        GpuRendererPort,
        ImageProcessingPort,
        PsdLayerInfo,
        PsdReaderPort,
        VideoPort,
        ValidationIssue,
        CompositorAgent,
        RendererAgent,
        AnimatorProtocol,
        PsdLayerDTO,
        PolicyTangibleRevelation,
        create_empty_timeline,
        describe_pre_production,
        get_module_version,
        get_temperament_from_string,
        temperament_to_dict,
        CompositorProtocol,
        RenderingProtocol,
        PROJECT_KEY_PATTERN,
        MANIFEST_HEADER,
        MAX_DURATION,
        MIN_DURATION,
        SCRIPTING_MODULE_NAME,
        BACKGROUND_COVERAGE_THRESHOLD,
        HORIZONTAL_ASPECT_RATIO_THRESHOLD,
        VERTICAL_ASPECT_RATIO_THRESHOLD,
        SequencePlan,
        SimulationMode,
        render_segment_value,
        RenderSegment,
        RenderSegmentValue,
        ValidationRuleValue,
        LayerTransition,
    )
except Exception:  # pragma: no cover
    pass


class ClassificationResult:  # type: ignore[no-redef]
    category: str
    reveal_style: object
    reason: str = ""
    direction: str = "top"

    def __init__(self, category, reveal_style, reason="", direction="top"):
        self.category = category
        self.reveal_style = reveal_style
        self.reason = reason
        self.direction = direction


class LayerClassification:  # type: ignore[no-redef]
    BACKGROUND = "BACKGROUND"

    @staticmethod
    def calculate_guess_from_name(name):
        text = str(getattr(name, "display_name", name) or name).lower()
        for key in ["background", "bg", "base", "canvas"]:
            if key in text:
                return LayerClassification.BACKGROUND
        return "ELEMENT"


class Orientation:  # type: ignore[no-redef]
    HORIZONTAL = "landscape"
    VERTICAL = "portrait"
    SQUARE = "square"


class PathDirection:  # type: ignore[no-redef]
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class RevealStyle:  # type: ignore[no-redef]
    BRUSH = "brush"
    DRAG = "drag"
    FADE = "fade"
    NONE = "none"


class SequencingStrategy:  # type: ignore[no-redef]
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


class LayerEntity:  # type: ignore[no-redef]
    pass


class TimelineEntity:  # type: ignore[no-redef]
    def __init__(self, timeline_id=None, duration=None, frame_rate=None, actions=None):
        self.timeline_id = timeline_id
        self.duration = duration
        self.frame_rate = frame_rate
        self.actions = actions or []


class TimelineAction:  # type: ignore[no-redef]
    def __init__(self, layer_id, start_time, duration, reveal_style):
        self.layer_id = layer_id
        self.start_time = start_time
        self.duration = duration
        self.reveal_style = reveal_style


class Duration:  # type: ignore[no-redef]
    def __init__(self, seconds=0.0):
        self.seconds = float(seconds)

    @property
    def total_seconds(self):
        return self.seconds


class FrameRate:  # type: ignore[no-redef]
    def __init__(self, fps=24.0):
        self.fps = float(fps)


class TimelineId:  # type: ignore[no-redef]
    def __init__(self, value="tl"):
        self.value = value


class BaseRenderSegment:  # type: ignore[no-redef]
    def __init__(
        self,
        segment_id,
        start_frame,
        end_frame,
        active_layers=None,
        complexity_score=1.0,
    ):
        self.segment_id = segment_id
        self.start_frame = int(start_frame)
        self.end_frame = int(end_frame)
        self.active_layers = list(active_layers or [])
        self.complexity_score = float(complexity_score)


class LayerAnalysis:  # type: ignore[no-redef]
    def __init__(self, layer_id, orientation, duration, area_ratio=0.0):
        self.layer_id = layer_id
        self.orientation = orientation
        self.duration = duration
        self.area_ratio = float(area_ratio)


class SimulationMode:  # type: ignore[no-redef]
    FAST = "fast"
    BALANCED = "balanced"
    CINEMATIC = "cinematic"


class Err:  # type: ignore[no-redef]
    pass


class Ok:  # type: ignore[no-redef]
    pass


class ResultBox:  # type: ignore[no-redef]
    pass


class HierarchyResult:  # type: ignore[no-redef]
    pass


STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"


class ModuleValidationReport:  # type: ignore[no-redef]
    def __init__(self, status="ok", issues=None):
        self.status = status
        self.issues = issues or []


class AssetId:  # type: ignore[no-redef]
    def __init__(self, value=None):
        self.value = value


class TimelineId:  # type: ignore[no-redef]
    def __init__(self, value=None):
        self.value = value


class WorldId:  # type: ignore[no-redef]
    def __init__(self, value=None):
        self.value = value


class LayerKind:  # type: ignore[no-redef]
    PIXEL = "pixel"
    GROUP = "group"
    TEXT = "text"
    ADJUSTMENT = "adjustment"
    EFFECT = "effect"
    MASK = "mask"
    UNKNOWN = "unknown"


class Vector2D:  # type: ignore[no-redef]
    def __init__(self, x=0.0, y=0.0):
        self.x = float(x)
        self.y = float(y)


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def plan_timeline(*args, **kwargs):
    raise NotImplementedError


BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
FADE_DURATION = 2.0
HOLD_DURATION = 1.0
INTRO_DURATION = 1.0
OUTRO_DURATION = 1.5
DEFAULT_ACTION_DURATION = 2.0
MIN_DURATION = 2.0
MAX_DURATION = 6.0
SCRIPTING_MODULE_NAME = "scripting"
BACKGROUND_COVERAGE_THRESHOLD = 0.8
HORIZONTAL_ASPECT_RATIO_THRESHOLD = 3.0
VERTICAL_ASPECT_RATIO_THRESHOLD = 1.0 / 3.0
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
FPS = 24.0
MANIFEST_HEADER = "manifest"
PROJECT_KEY_PATTERN = r"^[A-Z]{4,8}$"


__all__ = [
    "ScriptingAggregate",
    "PsdInputPort",
    "PsdReaderPort",
    "ScriptingAgent",
    "LayerClassifierProtocol",
    "VisualLayer",
    "RevealStyle",
    "BaseAlgorithmicTemperament",
    "BaseTemperamentProfile",
    "NarrativePerspective",
    "SequencePlanValue",
    "TimelineValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "TransitionValue",
    "WorldCoordinate",
    "ZoomLevel",
    "DocumentEntity",
    "CameraEntity",
    "WorldEntity",
    "SharedPsdReaderPort",
    "BaseEntity",
    "LayerId",
    "Uuid",
    "Timestamp",
    "ContentType",
    "ZLayer",
    "LayerName",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    "PixelDimension",
    "ProjectKeyVO",
    "ActionType",
    "LayerType",
    "WorldAggregate",
    "T",
    "ValidationRuleValue",
    "ScriptingProtocol",
    "ClassificationResult",
    "LayerClassification",
    "Orientation",
    "PathDirection",
    "SequencingStrategy",
    "LayerEntity",
    "TimelineEntity",
    "TimelineAction",
    "Duration",
    "FrameRate",
    "TimelineId",
    "BaseRenderSegment",
    "LayerAnalysis",
    "SimulationMode",
    "Err",
    "Ok",
    "ResultBox",
    "HierarchyResult",
    "BRUSH_DURATION",
    "DRAG_DURATION",
    "FADE_DURATION",
    "HOLD_DURATION",
    "INTRO_DURATION",
    "OUTRO_DURATION",
    "DEFAULT_ACTION_DURATION",
    "MIN_DURATION",
    "MAX_DURATION",
    "SCRIPTING_MODULE_NAME",
    "BACKGROUND_COVERAGE_THRESHOLD",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "VIDEO_WIDTH",
    "VIDEO_HEIGHT",
    "FPS",
    "MANIFEST_HEADER",
    "PROJECT_KEY_PATTERN",
    "write_text",
    "plan_timeline",
]
