"""
Purpose: API main entry point — launches the uvicorn ASGI server on port 8000.
"""

import modules.root_legacy_helper
import uvicorn
from modules.api.src.surface_api_main import app


def main():
    """Main API entry point."""
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
