"""
Module: taxonomy_action_result_vo.py

Purpose: Provide factory and formatting utilities for ActionResult.
"""

from typing import List, Optional

from modules.system.src.contract_system_protocol import ActionResult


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
