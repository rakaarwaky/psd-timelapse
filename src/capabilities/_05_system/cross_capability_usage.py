"""
Module: cross_capability_usage.py

Tujuan:
    Example cross-capability usage untuk mendemontrasikan NotificationPort, RandomPort, dan WorkerPort

Masalah:
    Perlu buktikan bagaimana penggunaan port baru untuk memberikan cross-capability usage
"""

from __future__ import annotations

from src.core._02_capabilities._05_system.system_protocol import (
    NotificationPort,
)
from src.core._02_capabilities._05_system.system_protocol import (
    RandomPort as RandomPortProtocol,
)
from src.core._02_capabilities._05_system.system_protocol import (
    WorkerPort as WorkerPortProtocol,
)

# Protocol bindings for cross-capability integration
_NOTIFY_PORT: type = NotificationPort
_RANDOM_PORT: type = RandomPortProtocol
_WORKER_PORT: type = WorkerPortProtocol

from src.core._02_capabilities._05_system._10_services.notification_service import (
    get_notification_port,
    notify_progress,
)
from src.core._02_capabilities._05_system._10_services.random_service import (
    get_random_port,
)
from src.core._02_capabilities._05_system._10_services.worker_service import (
    get_worker_port,
)


def example_notification_usage():
    """Demonstrasi NotificationPort cross-capability usage."""
    print("=== NotificationPort Cross-Capability Usage Example ===")

    # Get global notification port
    port = get_notification_port()

    # Define subscriber untuk progress updates dari Animator
    def on_anim_progress(event):
        print(f"Animator progress: {event.data.get('progress', 0.0):.2f}")

    # Subscribe to progress events from Animator
    subscriber_id = port.subscribe(
        name="AnimatorDirector",
        callback=on_anim_progress,
        level_filter=None,  # Menerima semua level
    )

    # Publish progress event
    notify_progress("AnimatorDirector", 0.45)
    notify_progress("AnimatorDirector", 0.85)

    # Unsubscribe setelah selesai
    port.unsubscribe(subscriber_id)


def example_random_usage():
    """Demonstrasi RandomPort cross-capability usage."""
    print("\n=== RandomPort Cross-Capability Usage Example ===")

    # Get global random port
    port = get_random_port()

    # Gunakan seeded random untuk reproducible hasil
    port.set_seed(12345)

    # Generate beberapa random numbers
    numbers = [port.rand(10, 100) for _ in range(5)]
    print(f"Seeded random numbers: {numbers}")

    # Gunakan choice untuk list item
    colors = ["red", "blue", "green", "yellow", "purple"]
    color = port.choice(colors)
    print(f"Random color selected: {color}")

    # Shuffle list
    items = [f"item_{i}" for i in range(10)]
    shuffled = port.shuffle(items)
    print(f"Shuffled items: {shuffled}")


def example_worker_usage():
    """Demonstrasi WorkerPort cross-capability usage."""
    print("\n=== WorkerPort Cross-Capability Usage Example ===")

    # Get global worker port
    port = get_worker_port(max_workers=2)

    # Submit background tasks

    def task1():
        import time

        time.sleep(1.0)
        return "Task 1 complete after 1s"

    def task2():
        import time

        time.sleep(0.5)
        return "Task 2 complete after 0.5s"

    # Submit tasks
    task1_id = port.submit(
        name="example_task1",
        func=task1,
        args=(),
        kwargs={},
    )
    task2_id = port.submit(
        name="example_task2",
        func=task2,
        args=(),
        kwargs={},
    )

    print(f"Submitted tasks: {task1_id}, {task2_id}")

    # Wait for completion
    result1 = port.get_task_result(task1_id, timeout=5.0)
    result2 = port.get_task_result(task2_id, timeout=5.0)

    print(f"Task 1 result: {result1}")
    print(f"Task 2 result: {result2}")

    # Get stats
    stats = port.get_stats()
    print(f"\nWorker stats: {stats}")


def example_integration():
    """Demonstrasi integrasi antar capabilities menggunakan System services."""
    print("\n=== Cross-Capability Integration Example ===")

    # 1. Animator menggunakan System NotificationPort
    print("1. Animator using System NotificationPort:")
    example_notification_usage()

    # 2. All capabilities using System RandomPort
    print("\n2. All capabilities using System RandomPort:")
    example_random_usage()

    # 3. Compositor using System WorkerPort
    print("\n3. Compositor using System WorkerPort:")
    example_worker_usage()


if __name__ == "__main__":
    example_integration()
