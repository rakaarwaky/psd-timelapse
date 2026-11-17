"""Dump the live FastAPI OpenAPI schema to fixtures/openapi.json.

Used by CI to detect backend schema drift: the checked-in snapshot is
regenerated, and ``git diff --exit-code`` fails when a response model
changed without updating the client contracts.
"""

from __future__ import annotations

import json
from pathlib import Path

from modules.api.src.root_api_container import ApiContainer

_FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "openapi.json"


def main() -> None:
    """Generate the OpenAPI JSON snapshot from the live FastAPI app."""
    app = ApiContainer().app
    schema = app.openapi()
    _FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    _FIXTURE.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
    print(f"wrote {_FIXTURE}")


if __name__ == "__main__":
    main()
