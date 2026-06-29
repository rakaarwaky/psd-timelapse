"""
Module: shared.common

Tujuan:
    Menyediakan shared types (taxonomy/contract) yang digunakan oleh semua feature modules.

Masalah:
    Tanpa central shared types, setiap module akan mendefinisikan ulang types yang sama,
    menyebabkan duplication dan inconsistency.

Solusi:
    Mendefinisikan common types sebagai single source of truth untuk base VOs, entities,
    errors, events, dan contract interfaces yang dibutuhkan lintas feature.
"""

# Taxonomy - Base types
from .taxonomy_base_vo import *
from .taxonomy_base_entity import *
from .taxonomy_base_error import *
from .taxonomy_base_event import *
from .taxonomy_common_types import *

# Taxonomy - Domain types
from .taxonomy_camera_vo import *
from .taxonomy_camera_entity import *
from .taxonomy_camera_event import *
from .taxonomy_config_vo import *
from .taxonomy_document_vo import *
from .taxonomy_document_entity import *
from .taxonomy_document_error import *
from .taxonomy_layer_vo import *
from .taxonomy_layer_entity import *
from .taxonomy_surface_vo import *
from .taxonomy_ui_vo import *
from .taxonomy_ui_entity import *
from .taxonomy_visual_vo import *
from .taxonomy_world_entity import *
from .taxonomy_jobs_api_vo import *
from .taxonomy_jobs_error import *

# Contract - Ports and protocols
from .contract_ports import *
from .contract_renderable import *
from .contract_adapter_registry import *
from .contract_agent_asset_manager import *
from .contract_agent_identity import *
from .contract_animator_port_protocol import *
from .contract_deterministic_bound import *
from .contract_image_processor_protocol import *
from .contract_io_adapter_protocol import *
from .contract_media_adapter_protocol import *
from .contract_telemetry_adapter_protocol import *

# Infrastructure - Null implementations
from .infrastructure_null_notifier import *
