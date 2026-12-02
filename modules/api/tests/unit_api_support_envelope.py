"""Shared assertion helpers for the local API test surface."""

from __future__ import annotations


def envelope(payload: object) -> dict[str, object]:
    """Assert the dashboard error contract and return its inner fields.

    Every error response on the local surface is exactly
    ``{"error": {"code", "message", "stage"}}``. Asserting the shape once here
    keeps the contract pinned in one place instead of three copies that can
    drift when the envelope changes.
    """
    assert isinstance(payload, dict), payload
    assert set(payload) == {"error"}, payload
    error = payload["error"]
    assert isinstance(error, dict), error
    assert set(error) == {"code", "message", "stage"}, error
    assert isinstance(error["code"], str) and error["code"], error
    assert isinstance(error["message"], str) and error["message"], error
    assert error["stage"] is None or isinstance(error["stage"], str), error
    return dict(error)


__all__ = ["envelope"]
