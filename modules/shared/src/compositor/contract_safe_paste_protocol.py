"""Contract protocol for SafePasteWorker interface.

Tujuan:
    Decouple PSD content composer from the safe-paste capability by
    providing a contract-layer callable that declares the public
    surface of SafePasteWorker.safe_paste.

Masalah:
    Capability files import SafePasteWorker from another capability
    module (capability -> capability import).

Solusi:
    Minimal Protocol in the contract layer matching the actual
    static method used by consumers.
"""

from __future__ import annotations

from typing import Any, Callable, Protocol


class SafePasteProtocol(Protocol):
    """Protocol matching SafePasteWorker.safe_paste signature."""

    def safe_paste(
        self, dest: Any, source: Any, pos: tuple[int, int], image_processor: Any
    ) -> Any: ...


# Module-level callable so consumers can import it directly
SafePasteFn: Callable[[Any, Any, tuple[int, int], Any], Any] = SafePasteProtocol.safe_paste  # type: ignore[misc]
