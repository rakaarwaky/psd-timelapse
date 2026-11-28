"""Local FastAPI entrypoint for the PSD Timelapse API surface."""

from __future__ import annotations

import logging
import os
import signal as _signal
import sys
from collections.abc import Callable
from pathlib import Path
from types import FrameType

_REPO_ROOT = Path(__file__).resolve().parent.parent
try:
    import modules as _packages_root

    # Editable installs resolve `modules` back to this checkout, so the insert
    # below is dead code there; a standalone install must not shadow the tree.
    _ROOT_INSTALLED = (
        Path(_packages_root.__file__).resolve().parent.parent == _REPO_ROOT
    )
except ImportError:
    _ROOT_INSTALLED = False
if not _ROOT_INSTALLED and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.api.src.root_api_container import ApiContainer
from modules.shared.src.common.taxonomy_common_error import CommonDomainError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.utility_common_network import (
    is_loopback_host,
)
from modules.shared.src.common.utility_common_request_context import (
    REQUEST_ID_ENV_VAR,
    bind_request_id,
    reset_request_id,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_utility_vo import (
    API_HOST_ENV_VAR,
    API_PORT_ENV_VAR,
    DEFAULT_API_HOST,
    DEFAULT_API_PORT,
    HOSTED_PROFILE_ENV_VAR,
    MAX_API_PORT,
    MIN_API_PORT,
    hosted_profile_enabled,
)
from modules.system.src.capabilities_system_logging import app_logger

#: The app logger the root configures below in ``main()``. Every layer resolves
#: the same stdlib-manager object by name (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)

#: What the shutdown path may legitimately hit: every declared domain/controller
#: failure plus the I/O and thread failures a wedged worker can surface. A
#: failure here is logged, never swallowed, so a stuck cancel stays visible.
_SHUTDOWN_FAILURES: tuple[type[Exception], ...] = (
    CommonDomainError,
    OSError,
    RuntimeError,
)

_ACTIVE_ORCHESTRATOR: ISystemAggregate | None = None
_SHUTDOWN_REQUESTED = False


def _cancel_active_render() -> None:
    """Ask the active run to stop so uvicorn's shutdown is not orphaned (R-01)."""
    orchestrator = _ACTIVE_ORCHESTRATOR
    if orchestrator is None:
        return
    try:
        orchestrator.cancel_render()
    except _SHUTDOWN_FAILURES as exc:
        _LOGGER.error("cancel-on-shutdown-failed: %s", exc)


def _install_signal_handlers(cancel: Callable[[], None]) -> None:
    """Cancel the active render on SIGTERM/SIGINT before uvicorn shuts down (R-01).

    The first signal asks the run to stop and hands uvicorn a
    ``KeyboardInterrupt`` so its bounded graceful shutdown runs; the second
    leaves immediately.
    """

    def _handler(signum: int, frame: FrameType | None) -> None:
        global _SHUTDOWN_REQUESTED
        if _SHUTDOWN_REQUESTED:
            raise SystemExit(1)
        _SHUTDOWN_REQUESTED = True
        cancel()
        raise KeyboardInterrupt from None

    _signal.signal(_signal.SIGTERM, _handler)
    _signal.signal(_signal.SIGINT, _handler)


def _resolve_bind_host() -> str:
    """Return the host to bind, refusing a non-loopback bind unless approved.

    An unauthenticated local API that answers on a LAN address lets any host
    that can reach the port start, cancel, and download renders. Passing
    ``--host 0.0.0.0`` straight through to uvicorn is not an approval either, so
    the operator has to say so with ``PSD_TIMELAPSE_HOSTED=1`` (S-01, SEC-2).
    """
    host = os.environ.get(API_HOST_ENV_VAR, DEFAULT_API_HOST).strip()
    if is_loopback_host(host):
        return host
    if not hosted_profile_enabled():
        print(
            f"Error: refusing to bind {host!r} without authentication. "
            f"{API_HOST_ENV_VAR} must be a loopback address "
            "(127.0.0.1, localhost, ::1) unless "
            f"{HOSTED_PROFILE_ENV_VAR}=1.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    _LOGGER.warning("hosted-profile: binding API on non-loopback %s", host)
    print(
        f"WARNING: Binding API to {host} (non-loopback): every host that can "
        "reach this port may start, cancel, and download renders.",
        file=sys.stderr,
    )
    return host


def _resolve_bind_port() -> int:
    """Return the validated TCP port, or exit 2 with the accepted range (C-01)."""
    raw_port = os.environ.get(API_PORT_ENV_VAR, str(DEFAULT_API_PORT))
    try:
        port = int(raw_port)
    except ValueError:
        port = -1
    if not MIN_API_PORT <= port <= MAX_API_PORT:
        print(
            f"Error: {API_PORT_ENV_VAR} must be "
            f"{MIN_API_PORT}-{MAX_API_PORT}, got: {raw_port!r}",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return port


def main() -> int:
    """Launch the local API server with uvicorn."""
    # Open the rotating app log before anything can log: the bind checks below
    # and the shutdown path write to it (merged-plan X-A1 moved this out of the
    # logger's construction).
    app_logger()
    import uvicorn

    config_path = os.environ.get("PSD_TIMELAPSE_CONFIG")
    host = _resolve_bind_host()
    port = _resolve_bind_port()
    # The server's own identifier names this process's start-up work; each
    # request binds its own on top of it. Released when the server stops.
    request_token = bind_request_id(os.environ.get(REQUEST_ID_ENV_VAR, ""))

    container = ApiContainer(
        config_path=None if config_path is None else FilePath(value=config_path)
    )
    global _ACTIVE_ORCHESTRATOR
    _ACTIVE_ORCHESTRATOR = container.system.orchestrator
    _install_signal_handlers(_cancel_active_render)
    try:
        uvicorn.run(
            container.app,
            host=host,
            port=port,
            timeout_graceful_shutdown=10,
            timeout_keep_alive=5,
            access_log=False,
        )
    finally:
        reset_request_id(request_token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
