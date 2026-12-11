"""System-layer value objects for configuration, runs, and run evidence."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, ClassVar

from modules.shared.src.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.taxonomy_xdg_paths_vo import XDGPaths
from modules.system.src.taxonomy_system_constant import (
    DEFAULT_CODEC,
    DEFAULT_CRF,
    DEFAULT_FRAME_RATE,
    DEFAULT_OUTPUT_HEIGHT,
    DEFAULT_OUTPUT_WIDTH,
    DEFAULT_PIXEL_FORMAT,
    DEFAULT_PRESET,
)
from modules.system.src.taxonomy_system_error import SystemErrorCode


@dataclass(frozen=True)
class MessageVO:
    """Human-readable string message."""

    value: str = ""


@dataclass(frozen=True)
class Timestamp:
    """Timestamp representing a point in time with UTC support."""

    epoch_seconds: float = 0.0

    @property
    def value(self) -> datetime:
        """Return the timestamp as an aware UTC datetime."""
        return datetime.fromtimestamp(self.epoch_seconds, tz=UTC)

    @classmethod
    def now(cls) -> Timestamp:
        """Return the current UTC wall-clock time."""
        return cls(epoch_seconds=datetime.now(tz=UTC).timestamp())

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Timestamp:
        """Build a timestamp from the serialized timestamp mapping."""
        raw_timestamp = data.get("timestamp", 0.0)
        if isinstance(raw_timestamp, (int, float)):
            return cls(epoch_seconds=float(raw_timestamp))
        if isinstance(raw_timestamp, str):
            return cls(epoch_seconds=datetime.fromisoformat(raw_timestamp).timestamp())
        raise TypeError("timestamp must be an epoch number or ISO-8601 string")


@dataclass(frozen=True)
class ToggleVO:
    """Boolean flag toggle."""

    value: bool = False


@dataclass(frozen=True)
class PixelDimension:
    """Pixel dimension value."""

    width: int = 0
    height: int = 0

    @classmethod
    def zero(cls) -> PixelDimension:
        """Return a dimension of zero width and height."""
        return cls(width=0, height=0)


@dataclass(frozen=True)
class CodecVO:
    """Validated video codec identifier."""

    value: str = DEFAULT_CODEC

    def __post_init__(self) -> None:
        """Reject empty codec identifiers."""
        if not self.value.strip():
            raise ValueError("codec is required")


@dataclass(frozen=True)
class CrfVO:
    """Validated constant-rate-factor value."""

    value: int = DEFAULT_CRF

    def __post_init__(self) -> None:
        """Reject negative CRF values."""
        if self.value < 0:
            raise ValueError("CRF must be non-negative")


@dataclass(frozen=True)
class PresetVO:
    """Validated encoder preset identifier."""

    value: str = DEFAULT_PRESET

    def __post_init__(self) -> None:
        """Reject empty encoder preset identifiers."""
        if not self.value.strip():
            raise ValueError("preset is required")


@dataclass(frozen=True)
class PixelFormatVO:
    """Validated P0 pixel format."""

    value: str = DEFAULT_PIXEL_FORMAT

    def __post_init__(self) -> None:
        """Enforce the P0 yuv420p pixel format."""
        if self.value != DEFAULT_PIXEL_FORMAT:
            raise ValueError("P0 requires yuv420p pixel format")


@dataclass(frozen=True)
class SystemConfigVO:
    """Validated local output and encoding configuration."""

    output_size: PixelDimension = field(
        default_factory=lambda: PixelDimension(
            width=DEFAULT_OUTPUT_WIDTH, height=DEFAULT_OUTPUT_HEIGHT
        )
    )
    frame_rate: FrameRate = field(
        default_factory=lambda: FrameRate(fps=DEFAULT_FRAME_RATE)
    )
    codec: CodecVO = field(default_factory=CodecVO)
    crf: CrfVO = field(default_factory=CrfVO)
    preset: PresetVO = field(default_factory=PresetVO)
    pixel_format: PixelFormatVO = field(default_factory=PixelFormatVO)
    output_dir: FilePath = field(
        default_factory=lambda: FilePath(value=str(XDGPaths.data_dir()))
    )
    workspace_dir: FilePath = field(
        default_factory=lambda: FilePath(value=str(XDGPaths.data_dir()))
    )
    cleanup_on_failure: bool = True

    def __post_init__(self) -> None:
        """Validate output geometry, encoding settings, and directories."""
        self._validate_output()
        self._validate_encoding()
        self._validate_paths()

    def _validate_output(self) -> None:
        """Reject non-positive output dimensions and frame rates."""
        if self.output_size.width <= 0 or self.output_size.height <= 0:
            raise ValueError("output dimensions must be positive")
        if self.frame_rate.fps <= 0:
            raise ValueError("frame rate must be positive")

    def _validate_encoding(self) -> None:
        """Reject invalid codec, CRF, and preset combinations."""
        if not self.codec.value or self.crf.value < 0 or not self.preset.value:
            raise ValueError("encoding configuration is invalid")

    def _validate_paths(self) -> None:
        """Reject empty output and workspace directories."""
        if not self.output_dir.value.strip() or not self.workspace_dir.value.strip():
            raise ValueError("output and workspace directories are required")


@dataclass(frozen=True)
class SystemStageTimeouts:
    """Wall-clock budget for each stage of one run.

    The budgets are deliberately generous: they exist to turn a wedged stage
    into a reported failure instead of a process that never returns, not to
    police a slow but healthy render. Documented budget for one whole run is
    :attr:`total` — the sum of the five stage budgets, which bounds
    ``wait_for_completion`` when the caller supplies no timeout of its own.

    ``compositing`` and ``encoding`` each carry 30 minutes because neither can
    be interrupted mid-frame or mid-flush: cancel latency is bounded by the
    slowest single composite (Compositor FRD) and FFmpeg drains on its own
    schedule. A caller may widen any budget; none may be set to zero.
    """

    validating: Duration = field(default_factory=lambda: Duration(seconds=300.0))
    planning: Duration = field(default_factory=lambda: Duration(seconds=900.0))
    animating: Duration = field(default_factory=lambda: Duration(seconds=900.0))
    compositing: Duration = field(default_factory=lambda: Duration(seconds=1800.0))
    encoding: Duration = field(default_factory=lambda: Duration(seconds=1800.0))

    # Timed stages in run order; ``idle``/``completed``/``failed``/``cancelled``
    # are terminal or waiting states and carry no budget of their own.
    STAGED: ClassVar[tuple[str, ...]] = (
        "validating",
        "planning",
        "animating",
        "compositing",
        "encoding",
    )

    def __post_init__(self) -> None:
        """Reject budgets a stage could never honour."""
        for name in self.STAGED:
            if getattr(self, name).seconds <= 0:
                raise ValueError(f"{name} stage timeout must be positive")

    def for_stage(self, stage: PipelineStage) -> Duration:
        """Return the budget for one timed stage, or zero for an untimed one."""
        name = stage.value.lower()
        if name not in self.STAGED:
            return Duration(seconds=0.0)
        return getattr(self, name)

    @property
    def total(self) -> Duration:
        """Return the whole-run budget: the sum of the stage budgets."""
        return Duration(
            seconds=sum(getattr(self, name).seconds for name in self.STAGED)
        )


@dataclass(frozen=True)
class RenderRequestVO:
    """One local PSD render request."""

    input_path: PsdFilePathVO
    output_path: FilePath | None = None
    workspace_path: FilePath | None = None
    png_sequence: bool = False
    raster_backend: str | None = None

    def __post_init__(self) -> None:
        """Require a non-empty PSD input path."""
        if not self.input_path.value.strip():
            raise ValueError("PSD input path is required")
        if not self.input_path.value.lower().endswith(".psd"):
            raise ValueError("P0 accepts only .psd input")


@dataclass(frozen=True)
class ProgressSnapshotVO:
    """Run-level progress snapshot with a monotonic percentage."""

    run_id: Uuid
    progress: PipelineProgress
    message: MessageVO = field(default_factory=MessageVO)
    overall_percent: float = 0.0

    def __post_init__(self) -> None:
        """Bound the overall percentage between 0 and 100."""
        if not 0.0 <= self.overall_percent <= 100.0:
            raise ValueError("overall progress must be between 0 and 100")

    @property
    def percent(self) -> float:
        """Return the bounded run-level percentage."""
        return self.overall_percent


@dataclass(frozen=True)
class SystemPipelineResultVO:
    """Successful artifact values returned by the downstream pipeline."""

    video_path: FilePath
    scripting_manifest_path: FilePath
    animator_manifest_path: FilePath
    total_frames: FrameCount
    frame_rate: FrameRate
    png_sequence: bool = False


@dataclass(frozen=True)
class RunPathsVO:
    """Concrete local paths owned by one render run."""

    run_id: Uuid
    output_path: FilePath
    workspace_path: FilePath
    log_path: FilePath


@dataclass(frozen=True)
class RunHandleVO:
    """Identity and initial state returned when a run is accepted."""

    run_id: Uuid
    state: PipelineStage
    input_path: PsdFilePathVO
    queued: bool = False
    output_path: FilePath | None = None


@dataclass(frozen=True)
class RunErrorVO:
    """Structured primary error context retained for a failed run."""

    code: SystemErrorCode
    message: MessageVO
    stage: PipelineStage


@dataclass(frozen=True)
class RunResultVO:
    """Terminal result and local evidence for one render run."""

    run_id: Uuid
    state: PipelineStage
    input_path: PsdFilePathVO
    video_path: FilePath | None = None
    scripting_manifest_path: FilePath | None = None
    animator_manifest_path: FilePath | None = None
    total_frames: FrameCount = field(default_factory=FrameCount)
    frame_rate: FrameRate = field(default_factory=FrameRate)
    duration: Duration = field(default_factory=Duration)
    started_at: Timestamp = field(default_factory=Timestamp.now)
    ended_at: Timestamp | None = None
    error: RunErrorVO | None = None
    evidence_paths: tuple[FilePath, ...] = ()
    png_sequence: bool = False

    @property
    def completed(self) -> bool:
        """Return whether a successful output may be exposed."""
        return self.state is PipelineStage.COMPLETED and self.video_path is not None


@dataclass(frozen=True)
class QueuedJobVO:
    """A queued render request waiting for the active job to finish."""

    run_id: Uuid
    request: RenderRequestVO
    progress_callback: Callable[[ProgressSnapshotVO], None] | None = None
    queued_at: Timestamp = field(default_factory=Timestamp.now)


@dataclass(frozen=True)
class ListRunsItemVO:
    """Reduced run view for the listing endpoint, covering queued, active, and terminal jobs."""

    run_id: str
    state: str
    input_path: str
    duration_s: float | None = None
    started_at: Timestamp | None = None


@dataclass(frozen=True)
class RunEvidenceVO:
    """Serializable references to logs and artifacts for a terminal run."""

    run_id: Uuid
    log_path: FilePath | None = None
    manifest_paths: tuple[FilePath, ...] = ()
    output_path: FilePath | None = None
    metadata: tuple[tuple[str, Any], ...] = ()


@dataclass(frozen=True)
class RunEvidenceRecordVO:
    """One line of run evidence under the single shared envelope (DEVOPS-11).

    Every evidence record written anywhere carries the same top-level keys —
    ``timestamp``, ``run_id``, ``stage``, ``status``, ``error_code``,
    ``error_detail``, ``duration``, and ``request_id`` when the record can be
    correlated to a request — so a reader can group by stage, filter by status,
    and join against the request log without branching on record type. Record
    payloads (percent, current, total, message) are appended through
    ``details``; they extend the envelope, they never replace one of its keys.

    ``status`` is the run status the record reports: ``"progress"`` for a
    snapshot taken mid-run, the terminal stage value (``completed``,
    ``failed``, ``cancelled``) for the snapshot that ended the run, and
    ``"error"`` for a failure or cancellation record.
    """

    run_id: Uuid
    status: str
    timestamp: Timestamp = field(default_factory=Timestamp.now)
    stage: str | None = None
    error_code: str | None = None
    error_detail: str | None = None
    duration: float | None = None
    request_id: str = ""
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_record(self) -> dict[str, Any]:
        """Return the flat mapping one evidence line serializes to."""
        record: dict[str, Any] = {
            "timestamp": self.timestamp.value.isoformat(),
            "run_id": str(self.run_id),
            "status": self.status,
            "stage": self.stage,
            "error_code": self.error_code,
            "error_detail": self.error_detail,
            "duration": self.duration,
        }
        if self.request_id:
            record["request_id"] = self.request_id
        record.update(self.details)
        return record


class SystemOperationVO(str, Enum):
    """Request verbs the System aggregate dispatches on."""

    LOAD_CONFIG = "load_config"
    START_RENDER = "start_render"
    RETRY_RENDER = "retry_render"
    GET_STATE = "get_state"
    GET_PROGRESS = "get_progress"
    CANCEL_RENDER = "cancel_render"
    GET_RUN_RESULT = "get_run_result"
    WAIT_FOR_COMPLETION = "wait_for_completion"
    INIT_WORKSPACE = "init_workspace"
    LIST_RUNS = "list_runs"
    GET_QUEUED_COUNT = "get_queued_count"


@dataclass(frozen=True)
class SystemRequestVO:
    """One requested System verb and its operands."""

    operation: SystemOperationVO = SystemOperationVO.LOAD_CONFIG
    request: RenderRequestVO | None = None
    run_id: Uuid | None = None
    target_dir: FilePath | None = None
    progress_callback: Callable[[ProgressSnapshotVO], None] | None = None


@dataclass(frozen=True)
class SystemResponseVO:
    """Envelope wrapping the concrete value each System verb returns."""

    operation: SystemOperationVO
    handle: RunHandleVO | None = None
    state: PipelineStage | None = None
    progress: ProgressSnapshotVO | None = None
    cancelled: bool = False
    result: RunResultVO | None = None
    config: SystemConfigVO | None = None
    workspace_init: Mapping[str, str] | None = None
    runs_list: list[ListRunsItemVO] | None = None


__all__ = [
    "CodecVO",
    "CrfVO",
    "ListRunsItemVO",
    "MessageVO",
    "PixelDimension",
    "PixelFormatVO",
    "PresetVO",
    "ProgressSnapshotVO",
    "QueuedJobVO",
    "RenderRequestVO",
    "RunErrorVO",
    "RunEvidenceRecordVO",
    "RunEvidenceVO",
    "RunHandleVO",
    "RunPathsVO",
    "RunResultVO",
    "SystemConfigVO",
    "SystemOperationVO",
    "SystemPipelineResultVO",
    "SystemRequestVO",
    "SystemResponseVO",
    "SystemStageTimeouts",
    "Timestamp",
    "ToggleVO",
]
