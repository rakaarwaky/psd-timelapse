"""Re-export of composition functions through the contract layer.

Tujuan:
    Provide a contract-layer import path for compose_from_render_states
    and compose_psd_content so that capability files can import them
    without violating AES201.

Masalah:
    Capability files need these functions but cannot import from
    another capability module.

Solusi:
    This contract-layer module re-exports the functions, breaking the
    capability-to-capability dependency chain.
"""

from modules.compositor.src.capabilities_frame_composer import (
    compose_from_render_states as compose_from_render_states,
)
from modules.compositor.src.capabilities_psd_content_composer import (
    compose_psd_content as compose_psd_content,
)

__all__ = ["compose_from_render_states", "compose_psd_content"]
