"""
Module: event_dispatcher.py

Tujuan:
    Domain events → Dispatched events with callback routing and log-level filtering

Masalah:
    Render/revelation/keyframe events need routing to registered callbacks with severity filtering

Solusi:
    Central event dispatcher: registers callbacks by type, dispatches RenderEvent/RevelationType/KeyframeType, maps PSD layers to DTOs
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from typing import Dict, List, Optional

from modules.system.src.contract_system_protocol import (
    Direction,
    DispatchedEvent,
    DocumentEntity,
    EventCallback,
    EventDispatcherConfig,
    EventLevel,
    KeyframeType,
    PathType,
    PsdLayerInfo,
    RenderEvent,
    RevelationType,
    ScriptingAgent,
    TimelineCapability,
)
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import (
    PsdLayerDataVO as PsdLayerDTO,
)


def _EventDispatcher____init__(self, config: Optional[EventDispatcherConfig] = None):
    self._config = config or EventDispatcherConfig()
    self._callbacks: Dict[str, List[EventCallback]] = {}
    self._history: List[DispatchedEvent] = []
    self._scripting_agent = ScriptingAgent()
    self._timeline_cap = TimelineCapability()


def _EventDispatcher__register_callback(
    self, event_type: str, callback: EventCallback
) -> None:
    """Register a callback for an event type."""
    if event_type not in self._callbacks:
        self._callbacks[event_type] = []
    self._callbacks[event_type].append(callback)


def _EventDispatcher__dispatch_render_event(
    self, frame: int, total_frames: int, stage: str
) -> DispatchedEvent:
    """
    Dispatch a render progress event.

    Creates a RenderEvent and routes it to registered callbacks.
    """
    if not self._config.enable_render_events:
        return DispatchedEvent(
            event_type="render",
            payload={"frame": frame},
            level=EventLevel.DEBUG,
            dispatched=False,
        )
    event = RenderEvent(frame=frame, total=total_frames, stage=stage)
    payload = {
        "frame": frame,
        "total": total_frames,
        "stage": stage,
        "percent": frame / max(total_frames, 1) * 100,
    }
    callbacks = self._callbacks.get("render", [])
    for cb in callbacks:
        try:
            cb(event)
        except Exception:
            pass
    dispatched = DispatchedEvent(
        event_type="render", payload=payload, level=EventLevel.INFO, dispatched=True
    )
    self._history.append(dispatched)
    return dispatched


def _EventDispatcher__dispatch_revelation_event(
    self, layer_id: str, revelation_type: RevelationType, direction: Direction
) -> DispatchedEvent:
    """
    Dispatch a layer revelation event.

    Routes based on revelation type (FADE, WIPE, etc.)
    and direction (UP, DOWN, LEFT, RIGHT).
    """
    rev_name = getattr(revelation_type, "value", str(revelation_type))
    dir_name = getattr(direction, "value", str(direction))
    payload = {"layer_id": layer_id, "revelation": rev_name, "direction": dir_name}
    callbacks = self._callbacks.get("revelation", [])
    for cb in callbacks:
        try:
            cb(payload)
        except Exception:
            pass
    dispatched = DispatchedEvent(
        event_type="revelation", payload=payload, level=EventLevel.INFO, dispatched=True
    )
    self._history.append(dispatched)
    return dispatched


def _EventDispatcher__dispatch_keyframe_event(
    self, frame: int, keyframe_type: KeyframeType
) -> DispatchedEvent:
    """
    Dispatch a keyframe type event.

    Routes based on keyframe type (LINEAR, BEZIER, STEP, etc.)
    """
    kf_name = getattr(keyframe_type, "value", str(keyframe_type))
    payload = {"frame": frame, "keyframe_type": kf_name}
    dispatched = DispatchedEvent(
        event_type="keyframe", payload=payload, level=EventLevel.DEBUG, dispatched=True
    )
    self._history.append(dispatched)
    return dispatched


def _EventDispatcher__get_history(self) -> List[DispatchedEvent]:
    """Get all dispatched events."""
    return self._history.copy()


def EventDispatcher(*args, **kwargs):
    """Factory compatibility wrapper replacing class `EventDispatcher`."""
    _obj = SimpleNamespace(_capability_name="EventDispatcher")
    setattr(
        _obj, "register_callback", MethodType(_EventDispatcher__register_callback, _obj)
    )
    setattr(
        _obj,
        "dispatch_render_event",
        MethodType(_EventDispatcher__dispatch_render_event, _obj),
    )
    setattr(
        _obj,
        "dispatch_revelation_event",
        MethodType(_EventDispatcher__dispatch_revelation_event, _obj),
    )
    setattr(
        _obj,
        "dispatch_keyframe_event",
        MethodType(_EventDispatcher__dispatch_keyframe_event, _obj),
    )
    setattr(_obj, "get_history", MethodType(_EventDispatcher__get_history, _obj))
    _EventDispatcher____init__(_obj, *args, **kwargs)
    return _obj


def map_psd_layers_to_dto(
    layers: List[PsdLayerInfo],
) -> List[PsdLayerDTO]:
    """
    Map PSD layer info objects to DTOs for cross-capability transfer.

    This is the System role's data mapping responsibility:
    transform between representations used by different roles.
    """
    dtos = []
    for layer in layers:
        dto = PsdLayerDTO(
            id=getattr(layer, "id", ""),
            name=getattr(layer, "name", ""),
            width=getattr(layer, "width", 0),
            height=getattr(layer, "height", 0),
            opacity=getattr(layer, "opacity", 255),
            visible=getattr(layer, "visible", True),
        )
        dtos.append(dto)
    return dtos


def build_document_entity(
    path: str,
    layers: List[PsdLayerInfo],
) -> DocumentEntity:
    """
    Build a DocumentEntity from PSD layer data.

    The System role constructs the document entity that represents
    the complete PSD file in the domain model.
    """
    # Determine path type
    path_type = PathType.ABSOLUTE if path.startswith("/") else PathType.RELATIVE
    path_type_val = path_type if hasattr(path_type, "value") else PathType

    return DocumentEntity(
        path=path,
        path_type=path_type_val,
        layer_count=len(layers),
    )
