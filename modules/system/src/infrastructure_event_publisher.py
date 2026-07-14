"""
Module: event_publisher.py

Tujuan:
    Domain events → Published events to event bus

Masalah:
    Capabilities need a simple API to publish events without direct bus coupling

Solusi:
    Publisher facade that wraps event bus with typed publish methods per event type
"""

from __future__ import annotations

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
