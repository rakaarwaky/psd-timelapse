"""
Module: taxonomy_action_result_vo.py

Tujuan:
    Provide factory and formatting utilities for ActionResult.

Masalah:
    The Taxonomy Lean Rule prohibits runtime logic (like factory methods with conditions and string formatting) inside the taxonomy layer's value objects.

Solusi:
    Moved `ok()`, `fail()`, and `describe()` methods from `ActionResult` to a dedicated factory in the capabilities layer to maintain taxonomy purity.
"""

from typing import List, Optional

from src.core._01_taxonomy._01_value_objects._00_primitives.action_result import (
    ActionResult,
)


def create_success_result(
    action_id: str, affected: Optional[List[str]] = None
) -> ActionResult:
    """Create a successful ActionResult."""
    return ActionResult(
        success=True, action_id=action_id, affected_ids=tuple(affected or [])
    )


def create_failure_result(action_id: str, message: str) -> ActionResult:
    """Create a failed ActionResult."""
    return ActionResult(success=False, action_id=action_id, error_message=message)


def describe_action_result(result: ActionResult) -> str:
    """Get a user-friendly summary of the action result."""
    status = "Success" if result.success else f"Failure ({result.error_message})"
    return f"Action {result.action_id}: {status} [{result.execution_time_ms:.1f}ms]"
