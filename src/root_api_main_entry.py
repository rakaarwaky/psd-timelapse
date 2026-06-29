"""API entry point — bootstraps the FastAPI server from the API module."""

import uvicorn
from modules.api.src.surface_api_surface import create_app


def main() -> None:
    """Main API entry point — creates the FastAPI app and starts the server."""
    app = create_app()
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
