"""Local FastAPI entrypoint for the PSD Timelapse API surface."""

from __future__ import annotations

import os
import signal as _signal
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
try:
    import modules as _packages_root

    # Editable installs resolve `modules` back to this checkout, so the insert
    # below is dead code there; a standalone install must not shadow the tree.
    _ROOT_INSTALLED = Path(_packages_root.__file__).resolve().parent.parent == _REPO_ROOT
except ImportError:
    _ROOT_INSTALLED = False
if not _ROOT_INSTALLED and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.api.src.root_api_container import ApiContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath

_SHUTDOWN_REQUESTED = False


def _install_signal_handlers(cancel: object) -> None:
    """Cancel the active render on SIGTERM/SIGINT before uvicorn shuts down (R-01)."""
    def _handler(signum: int, frame: object) -> None:
        global _SHUTDOWN_REQUESTED
        if _SHUTDOWN_REQUESTED:
            raise SystemExit(1)
        _SHUTDOWN_REQUESTED = True
        try:
            cancel()  # type: ignore[operator]
        except Exception:  # noqa: BLE001, S110 — signal handler safety
            pass
        raise KeyboardInterrupt from None

    _signal.signal(_signal.SIGTERM, _handler)
    _signal.signal(_signal.SIGINT, _handler)


def main() -> int:
    """Launch the local API server with uvicorn."""
    import uvicorn

    config_path = os.environ.get("PSD_TIMELAPSE_CONFIG")

    raw_port = os.environ.get("PSD_API_PORT", "8000")
    try:
        port = int(raw_port)
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        print(f"Error: PSD_API_PORT must be 1-65535, got: {raw_port!r}")
        return 2

    host = os.environ.get("PSD_API_HOST", "127.0.0.1")

    if host not in ("127.0.0.1", "localhost", "::1"):
        print(
            f"WARNING: Binding API to {host} (non-loopback). "
            "Set PSD_API_CORS_ORIGINS to restrict browser origins.",
            file=sys.stderr,
        )

    container = ApiContainer(
        config_path=None if config_path is None else FilePath(value=config_path)
    )

    def _cancel_active() -> None:
        try:
            container.system.orchestrator.cancel_render()
        except Exception:  # noqa: BLE001, S110 — signal handler safety
            pass

    _install_signal_handlers(_cancel_active)
    uvicorn.run(
        container.app,
        host=host,
        port=port,
        timeout_graceful_shutdown=10,
        timeout_keep_alive=5,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
