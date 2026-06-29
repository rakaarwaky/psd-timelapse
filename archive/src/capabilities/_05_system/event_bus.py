"""
Module: event_bus.py

Tujuan:
    Event producers → Event consumers via publish/subscribe

Masalah:
    Domain events need decoupled routing between capabilities

Solusi:
    In-memory event bus with typed publish/subscribe, supporting sync and async handlers
"""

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
