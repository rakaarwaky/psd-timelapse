"""Local FastAPI entrypoint for the PSD Timelapse API surface."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.api.src.root_api_container import ApiContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath


def main() -> int:
    """Launch the local API server with uvicorn."""
    import uvicorn

    config_path = os.environ.get("PSD_TIMELAPSE_CONFIG")
    app = ApiContainer(
        config_path=None if config_path is None else FilePath(value=config_path)
    ).app
    uvicorn.run(
        app,
        host=os.environ.get("PSD_API_HOST", "127.0.0.1"),
        port=int(os.environ.get("PSD_API_PORT", "8000")),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
