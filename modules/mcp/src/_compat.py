"""Compatibility bridge for archive imports — transitional.

Adds archive/src to Python path so old-style src.* imports from
the pre-migration codebase still resolve. Remove this file when
all MCP surfaces are migrated to reference AES modules directly.
"""

import os
import sys

_archive_src = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../archive/src")
)
if _archive_src not in sys.path:
    sys.path.insert(0, _archive_src)
