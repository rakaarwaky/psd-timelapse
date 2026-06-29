"""
Tujuan:
    Provide unit tests for the Dead Letter Queue.
Masalah:
    DLQ logic governs failing message retry and cleanup, which is critical for resilience.
Solusi:
    Implement pytest tests asserting message addition, inspection, retry, handlers, and stats.
"""

import pytest


@pytest.fixture
def dlq():
    from src.infrastructure._04_messaging._02_pubsub.dead_letter_queue import (
        DeadLetterQueue,
    )

    return DeadLetterQueue(name="test_dlq")


@pytest.mark.asyncio
async def test_dlq_add_and_inspect(dlq):
    msg_id = await dlq.add_failed_message(
        original_message={"action": "render"},
        error=ValueError("Bad payload"),
        source_queue="main_queue",
        failed_attempts=1,
        metadata={"user_id": 123},
    )

    assert msg_id is not None
    msg = await dlq.inspect_message(msg_id)
    assert msg.original_message == {"action": "render"}
    assert "Bad payload" in msg.error
    assert msg.source_queue == "main_queue"
    assert msg.failed_attempts == 1

    stats = dlq.get_stats()
    assert stats.total_messages == 1
    assert stats.pending_messages == 1


@pytest.mark.asyncio
async def test_dlq_retry_and_handlers(dlq):
    executed = []

    async def my_retry_handler(msg):
        executed.append(msg.id)

    dlq.add_retry_handler(my_retry_handler)

    msg_id = await dlq.add_failed_message("data", Exception("err"), "main")

    success = await dlq.retry_message(msg_id)
    assert success is True
    assert msg_id in executed

    stats = dlq.get_stats()
    assert stats.pending_messages == 0
    assert stats.retried_messages == 1
    assert stats.resolved_messages == 1  # retry also removes via resolution="retried"


@pytest.mark.asyncio
async def test_dlq_retry_all(dlq):
    await dlq.add_failed_message("m1", Exception(), "q1")
    await dlq.add_failed_message("m2", Exception(), "q1")

    results = await dlq.retry_all()
    assert results["success"] == 2
    assert results["failed"] == 0
    assert len(results["details"]) == 2


@pytest.mark.asyncio
async def test_dlq_remove_and_clear(dlq):
    msg_id1 = await dlq.add_failed_message("1", Exception(), "q")
    await dlq.add_failed_message("2", Exception(), "q")

    await dlq.remove_message(msg_id1, resolution="dropped")

    stats = dlq.get_stats()
    assert stats.pending_messages == 1
    assert stats.resolved_messages == 1

    await dlq.clear(resolved_only=True)
    assert len(dlq.get_messages(unresolved_only=False)) == 1

    await dlq.clear(resolved_only=False)
    assert len(dlq.get_messages(unresolved_only=False)) == 0
