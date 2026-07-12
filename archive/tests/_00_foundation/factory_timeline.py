"""
Module: factory_timeline.py

Tujuan:
    Menyediakan factory untuk membangun TimelineAggregate dan TimelineAction mock yang digunakan di seluruh test suite.

Masalah:
    Duplikasi konstruksi timeline mock menyebabkan inkonsistensi dalam test data dan mempersulit debugging.

Solusi:
    Factory function terpusat (make_timeline, make_action) dengan default sensible yang dapat di-override per test.
"""

from typing import Any


def create_mock_timeline() -> Any:
    """Create a mock TimelineEntity."""
    try:
        from tests._00_foundation.domain_imports import (  # noqa: PLC0415
            TimelineEntity,
        )

        return TimelineEntity(duration=10.0)
    except ImportError:
        return None


def create_mock_actions(count: int = 3) -> list[Any]:
    """Create basic actions."""
    try:
        from tests._00_foundation.domain_imports import (  # noqa: PLC0415
            Action,
            ActionType,
            Duration,
        )

        actions = []
        for i in range(count):
            actions.append(
                Action(
                    action_type=ActionType.ZOOM,
                    duration=Duration(1.0),
                    target_id=f"layer_{i}",
                )
            )
        return actions
    except ImportError:
        return []
