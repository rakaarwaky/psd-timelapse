"""Local scripting protocol re-exports from shared + scripting-local contracts."""

from __future__ import annotations

from .contract_psd_reader_port import PsdInputPort, PsdReaderPort
from .contract_scripting_aggregate import ScriptingAggregate

try:
    from modules.shared.src.scripting.contract_scripting_protocol import *  # type: ignore[import]
except Exception:  # pragma: no cover
    pass

__all__ = [
    "ScriptingAggregate",
    "PsdInputPort",
    "PsdReaderPort",
]
