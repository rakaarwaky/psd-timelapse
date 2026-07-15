"""
Purpose: Merged event concern — event bus, event dispatcher, and event publisher.
"""

from __future__ import annotations


# ---- from infrastructure_event_bus.py ----


from typing import Any, Callable, Dict, List

from types import SimpleNamespace


def _get_subscribers() -> Dict[str, List[Callable]]:
    if not hasattr(_get_subscribers, "value"):
        _get_subscribers.value = {}
    return _get_subscribers.value


def subscribe(event_type: str, handler: Callable):
    """Subscribe to an event type."""
    subscribers = _get_subscribers()
    if event_type not in subscribers:
        subscribers[event_type] = []
    subscribers[event_type].append(handler)


def publish(event_type: str, payload: Any):
    """Publish an event to all subscribers."""
    subscribers = _get_subscribers()
    if event_type in subscribers:
        for handler in subscribers[event_type]:
            handler(payload)


def EventBus(*args, **kwargs):
    """Factory compatibility wrapper replacing former EventBus class."""
    _obj = SimpleNamespace(_capability_name="EventBus")
    setattr(_obj, "subscribe", subscribe)
    setattr(_obj, "publish", publish)
    return _obj


# ---- from infrastructure_event_dispatcher.py ----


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


# ---- from infrastructure_event_publisher.py ----


from modules.system.src.contract_system_protocol import EVENT_HISTORY_MAX

from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional

# UNRESOLVED: Event, EventType — no modules.* equivalent found (src.core only)
from ..system_protocol import Event, EventType  # type: ignore

# Type alias for event handlers
EventHandler = Callable[[Event], None]

# ============================================================
# Module-level State (Lazy)
# ============================================================


def _state():
    if not hasattr(_state, "value"):
        _state.value = SimpleNamespace(
            handlers={},
            global_handlers=[],
            event_history=[],
            max_history=EVENT_HISTORY_MAX,
        )
    return _state.value


# ============================================================
# Subscription Management
# ============================================================


def subscribe(event_type: EventType, handler: EventHandler) -> None:
    """
    Subscribe to a specific event type.
    """
    state = _state()
    if event_type not in state.handlers:
        state.handlers[event_type] = []
    state.handlers[event_type].append(handler)


def subscribe_all(handler: EventHandler) -> None:
    """
    Subscribe to all events.
    """
    _state().global_handlers.append(handler)


def unsubscribe(event_type: EventType, handler: EventHandler) -> bool:
    """
    Unsubscribe from a specific event type.
    """
    state = _state()
    if event_type in state.handlers:
        try:
            state.handlers[event_type].remove(handler)
            return True
        except ValueError:
            pass
    return False


def unsubscribe_all(handler: EventHandler) -> bool:
    """
    Unsubscribe from all events.
    """
    try:
        _state().global_handlers.remove(handler)
        return True
    except ValueError:
        return False


# ============================================================
# Publishing
# ============================================================


def publish(event: Event) -> int:
    """
    Publish an event to all subscribers.
    """
    handler_count = 0

    # Store in history
    _add_to_history(event)

    # Call specific handlers
    state = _state()
    if event.event_type in state.handlers:
        for handler in state.handlers[event.event_type]:
            try:
                handler(event)
                handler_count += 1
            except Exception as e:
                # Log error but continue
                print(f"EventPublisher: Handler error: {e}")

    # Call global handlers
    for handler in state.global_handlers:
        try:
            handler(event)
            handler_count += 1
        except Exception as e:
            print(f"EventPublisher: Global handler error: {e}")

    return handler_count


def emit(
    event_type: EventType,
    data: Optional[Dict[str, Any]] = None,
    source: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> Event:
    """
    Create and publish an event in one call.
    """
    event = Event(
        event_type=event_type,
        data=data or {},
        source=source,
        correlation_id=correlation_id,
    )
    publish(event)
    return event


# ============================================================
# History
# ============================================================


def _add_to_history(event: Event) -> None:
    """Add event to history with size limit."""
    state = _state()
    state.event_history.append(event)
    if len(state.event_history) > state.max_history:
        state.event_history.pop(0)


def get_history(
    event_type: Optional[EventType] = None,
    limit: int = 100,
) -> List[Event]:
    """
    Get event history.
    """
    events = _state().event_history

    if event_type:
        events = [e for e in events if e.event_type == event_type]

    return events[-limit:]


def clear_history() -> None:
    """Clear event history."""
    _state().event_history.clear()


# ============================================================
# Utility
# ============================================================


def get_subscriber_count(event_type: Optional[EventType] = None) -> int:
    """
    Get number of subscribers.
    """
    state = _state()
    if event_type:
        return len(state.handlers.get(event_type, []))

    total = len(state.global_handlers)
    for handlers in state.handlers.values():
        total += len(handlers)
    return total


def clear_all_subscriptions() -> None:
    """Remove all subscriptions."""
    state = _state()
    state.handlers.clear()
    state.global_handlers.clear()
