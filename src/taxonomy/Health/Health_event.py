"""Goal: System health events — warnings, errors, recovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.taxonomy.Document.Document_vo import Timestamp
from src.taxonomy.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    HealthEventName,
    JobId,
    WarningMessage,
    ComponentName,
    ErrorCode,
    ErrorMessage,
    RecoveryAction,
    StackTrace,
    MemoryMB,
    DiskGB,
    FilePathValue,
)


@dataclass(frozen=True)
class WarningRaisedEvent:
    """Public event: System warning raised."""

    message: WarningMessage
    component: ComponentName
    job_id: Optional[JobId] = None
    context: Dict[str, Any] = field(default_factory=dict)
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, Any] = {
            "message": self.message.value,
            "component": self.component.value,
            **self.context,
        }
        return EventPayload.create(
            event_type=HealthEventName.WARNING_RAISED,
            category=EventCategory.HEALTH,
            source=EventSource.SYSTEM,
            severity=EventSeverity.WARNING,
            data=data,
            job_id=str(self.job_id) if self.job_id else None,
        )


@dataclass(frozen=True)
class ErrorOccurredEvent:
    """Public event: System error occurred."""

    error_code: ErrorCode
    error_message: ErrorMessage
    component: ComponentName
    traceback: Optional[StackTrace] = None
    job_id: Optional[JobId] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, Any] = {
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
            "component": self.component.value,
        }
        if self.traceback:
            data["traceback"] = self.traceback.value
        return EventPayload.create(
            event_type=HealthEventName.ERROR_OCCURRED,
            category=EventCategory.HEALTH,
            source=EventSource.SYSTEM,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=str(self.job_id) if self.job_id else None,
        )


@dataclass(frozen=True)
class SystemRecoveredEvent:
    """Public event: System recovered from error."""

    error_code: ErrorCode
    recovery_action: RecoveryAction
    component: ComponentName
    job_id: Optional[JobId] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=HealthEventName.SYSTEM_RECOVERED,
            category=EventCategory.HEALTH,
            source=EventSource.SYSTEM,
            data={
                "error_code": self.error_code.value,
                "recovery": self.recovery_action.value,
                "component": self.component.value,
            },
            job_id=str(self.job_id) if self.job_id else None,
        )


@dataclass(frozen=True)
class MemoryHighEvent:
    """Public event: Memory usage exceeded threshold."""

    current: MemoryMB
    threshold: MemoryMB
    job_id: Optional[JobId] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=HealthEventName.MEMORY_HIGH,
            category=EventCategory.HEALTH,
            source=EventSource.SYSTEM,
            severity=EventSeverity.WARNING,
            data={
                "current_mb": self.current.value,
                "threshold_mb": self.threshold.value,
                "exceeded_by_mb": self.current.value - self.threshold.value,
            },
            job_id=str(self.job_id) if self.job_id else None,
        )


@dataclass(frozen=True)
class DiskSpaceLowEvent:
    """Public event: Disk space running low."""

    available: DiskGB
    threshold: DiskGB
    path: FilePathValue
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=HealthEventName.DISK_SPACE_LOW,
            category=EventCategory.HEALTH,
            source=EventSource.SYSTEM,
            severity=EventSeverity.WARNING,
            data={
                "available_gb": self.available.value,
                "threshold_gb": self.threshold.value,
                "path": self.path.value,
            },
        )


__all__ = [
    "WarningRaisedEvent",
    "ErrorOccurredEvent",
    "SystemRecoveredEvent",
    "MemoryHighEvent",
    "DiskSpaceLowEvent",
]
