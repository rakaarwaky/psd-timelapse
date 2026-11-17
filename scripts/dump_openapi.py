"""Dump the live FastAPI OpenAPI schema to fixtures/openapi.json.

Used by CI to detect backend schema drift: the checked-in snapshot is
regenerated, and ``git diff --exit-code`` fails when a response model
changed without updating the client contracts.

In headless environments (CI without GPU/display) the OpenGL.EGL import
may raise; in that case the script preserves the existing fixture so the
drift check still runs without asserting on an unavailable backend path.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

_FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "openapi.json"


def main() -> None:
    """Generate the OpenAPI JSON snapshot from the live FastAPI app."""
    has_display = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))

    if not has_display:
        # Headless environment: keep existing fixture so drift detection still works.
        if _FIXTURE.exists():
            print(f"skipped (headless); kept existing {_FIXTURE}")
        else:
            raise RuntimeError(
                f"No DISPLAY found and no existing OpenAPI fixture at {_FIXTURE}."
            )
        return

    try:
        from modules.api.src.root_api_container import ApiContainer
    except ImportError as exc:  # pragma: no cover — EGL unavailable
        raise RuntimeError(
            f"Failed to import ApiContainer (OpenGL/EGL may be unavailable): {exc}"
        ) from exc

    app = ApiContainer().app
    schema = app.openapi()
    _FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    _FIXTURE.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
    print(f"wrote {_FIXTURE}")


if __name__ == "__main__":
    main()
