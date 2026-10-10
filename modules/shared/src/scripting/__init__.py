"""Active shared contracts and taxonomy for PSD Timelapse Scripting."""

from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)

from .contract_layer_classifier_protocol import ILayerClassifierProtocol
from .contract_manifest_writer_protocol import (
    IManifestWriterProtocol,
    ScriptingIManifestWriterProtocol,
)
from .contract_psd_reader_protocol import IPsdInputProtocol
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_timeline_calculator_protocol import ITimelineCalculatorProtocol
from .taxonomy_scripting_constant import (
    DIAGONAL_ANGLE_TOLERANCE,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from .taxonomy_scripting_entity import TimelineEntity
from .taxonomy_scripting_error import (
    LayerClassificationError,
    PsdParseError,
    PsdValidationError,
    ScriptingError,
    ScriptingManifestError,
    TimelineCalculationError,
)
from .taxonomy_scripting_vo import (
    AspectRatioVO,
    ClassificationResult,
    LayerNameVO,
    LayerVO,
    PsdInfoVO,
    RevealStyleVO,
    TimelineAction,
    TimelineConfigVO,
)

__all__ = [
    "DIAGONAL_ANGLE_TOLERANCE",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "AspectRatioVO",
    "ClassificationResult",
    "ILayerClassifierProtocol",
    "IManifestWriterProtocol",
    "IPsdInputProtocol",
    "ITimelineCalculatorProtocol",
    "LayerClassificationError",
    "LayerNameVO",
    "LayerVO",
    "ManifestPathVO",
    "PsdFilePathVO",
    "PsdInfoVO",
    "PsdParseError",
    "PsdValidationError",
    "RevealStyleVO",
    "ScriptingAggregate",
    "ScriptingError",
    "ScriptingIManifestWriterProtocol",
    "ScriptingManifestError",
    "TimelineAction",
    "TimelineCalculationError",
    "TimelineConfigVO",
    "TimelineEntity",
]
