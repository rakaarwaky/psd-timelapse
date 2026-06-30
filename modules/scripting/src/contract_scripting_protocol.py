"""
Contract Scripting Protocol — local re-export shim.

Re-exports the local compatibility module so files importing
`contract_scripting_protocol` continue to work without depending on
the broken `src.core.*` import paths.
"""

from __future__ import annotations

from .scripting_protocol import *  # noqa: F401,F403

__all__ = [
    "ScriptingAggregate",
    "PsdInputPort",
    "PsdReaderPort",
    "ScriptingAgent",
    "VisualLayer",
]
