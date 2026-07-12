"""
Tujuan:
    Provide unit tests for InMemoryEventBus.
Masalah:
    In-memory messaging must properly distribute events handling sync and async contexts, as well as wildcard subscriptions.
Solusi:
    Implement pytest tests using pytest-asyncio to verify pub/sub mechanics, history tracking, and async execution.
"""

import asyncio

import pytest

from src.bootstrap._03_testing.test_domain_bridge import EventPayload, InMemoryEventBus


@pytest.fixture
def event_bus():
    return InMemoryEventBus()


@pytest.mark.asyncio
async def test_publish_and_subscribe_async(event_bus):
    received_payload = None

    async def my_handler(payload: EventPayload):
        nonlocal received_payload
        received_payload = payload

    event_bus.subscribe("user.created", my_handler)

    # Publish async
    await event_bus.publish_async("user.created", {"user_id": 123})

    # Let async tasks complete
    await asyncio.sleep(0)

    assert received_payload is not None
    assert received_payload.event_type == "user.created"
    assert received_payload.data == {"user_id": 123}


@pytest.mark.asyncio
async def test_publish_sync(event_bus):
    received_payload = None

    def my_sync_handler(payload: EventPayload):
        nonlocal received_payload
        received_payload = payload

    event_bus.subscribe("order.placed", my_sync_handler)

    # Run in a synchronous context
    corr_id = event_bus.publish("order.placed", {"amount": 500})

    # Let background tasks complete
    await asyncio.sleep(0.01)

    assert corr_id is not None
    assert received_payload is not None
    assert received_payload.event_type == "order.placed"
    assert received_payload.data == {"amount": 500}


@pytest.mark.asyncio
async def test_wildcard_subscription(event_bus):
    received_events = []

    async def wildcard_handler(payload: EventPayload):
        received_events.append(payload.event_type)

    event_bus.subscribe("system.*", wildcard_handler)

    await event_bus.publish_async("system.startup", {})
    await event_bus.publish_async("system.shutdown", {})
    await event_bus.publish_async("user.login", {})  # Should not be received

    await asyncio.sleep(0)  # allow handlers to run

    assert "system.startup" in received_events
    assert "system.shutdown" in received_events
    assert "user.login" not in received_events
    assert event_bus.get_subscribers_count("system.startup") == 1


def test_history_and_stats(event_bus):
    def dummy_handler(payload):
        pass

    event_bus.subscribe("test.event", dummy_handler)
    event_bus.publish("test.event", {"id": 1})
    event_bus.publish("test.event", {"id": 2})

    history = event_bus.get_event_history("test.event")
    assert len(history) == 2
    assert history[0].data["id"] == 1

    stats = event_bus.get_stats()
    assert stats["total_events"] == 2
    assert "test.event" in stats["event_types"]


def test_unsubscribe_and_clear(event_bus):
    def dummy_handler(payload):
        pass

    unsubscribe_fn = event_bus.subscribe("evt1", dummy_handler)
    assert event_bus.get_subscribers_count("evt1") == 1

    # Unsubscribe using the returned function wrapper requires calling it
    unsubscribe_fn()
    assert event_bus.get_subscribers_count("evt1") == 0

    event_bus.subscribe("evt2", dummy_handler)
    event_bus.clear_subscribers("evt2")
    assert event_bus.get_subscribers_count("evt2") == 0

    event_bus.subscribe("evt3", dummy_handler)
    event_bus.clear_subscribers()
    assert event_bus.get_subscribers_count("evt3") == 0
