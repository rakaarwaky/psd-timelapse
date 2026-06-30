"""
Module: external_protocol.py

Tujuan:
    Facade internal untuk impor dari Core/Taxonomy ke modul External.

Masalah:
    Ketergantungan External pada Core harus dikelola dengan hati-hati untuk memudahkan refactoring dan menjaga kebersihan arsitektur hexagonal.

Solusi:
    Menyediakan titik tunggal (bridge) untuk semua tipe data, port, dan entity yang dibutuhkan oleh implementasi adapter di bawah folder _03_external.
"""

# Ports
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    LayerId,
    Uuid,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import LayerKind
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import Vector2

# Value Objects & DTOs
from src.core._01_taxonomy._01_value_objects._00_primitives.visual import BlendMode
from src.core._01_taxonomy._01_value_objects._01_geometry.angle import Angle
from src.core._01_taxonomy._01_value_objects._02_visual.opacity_value import Opacity
from src.core._01_taxonomy._01_value_objects._02_visual.resolution_value import (
    Resolution,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.dpi import DotsPerInch
from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    IdentityMetadata,
    IdentityStatus,
    PersistentIdentity,
)
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity, Transform

# Entities & Aggregates
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._03_aggregates._00_world import WorldAggregate as WorldEntity
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.cursor_overlay_port import (
    CursorOverlayPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_library_port import (
    ImageLibraryPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.layer_compositor_port import (
    LayerCompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.renderer_port import (
    RendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.math.array_math_port import (
    ArrayMathPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdLayerInfo,
    PsdReaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import VideoPort
from src.core._01_taxonomy._05_contracts._01_ports.primary.frame_output_port import (
    FrameData,
    FrameOutputPort,
    OutputFormat,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.psd_input_port import (
    PsdInputPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.secondary.Port_Monitoring import (
    LogLevel,
    MonitoringPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.asset_provider_port import (
    AssetProviderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.cache_port import CachePort
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import (
    FileSystemPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import LoggerPort
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    DomainEvent,
    EventCallback,
    EventPayload,
    NotificationPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import RandomPort
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort
from src.core._01_taxonomy._05_contracts._01_ports.system.visual_debug_port import (
    VisualDebuggerPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.ui.ui_renderer_port import (
    UIRendererPort as UiRendererPort,
)
from src.core._01_taxonomy._05_contracts._03_adapters import AdapterInfo, AdapterMixin
from src.core._01_taxonomy._07_dtos._01_psd.layer import PsdLayerDTO

# Capabilities (Cross-Capability utilities)
from src.core._02_capabilities._05_system._06_mappers.coordinate_mapper import (
    CoordinateMapper,
)

__all__ = [
    # Ports
    "CompositorPort",
    "RendererPort",
    "FrameData",
    "FrameOutputPort",
    "OutputFormat",
    "VideoPort",
    "TimePort",
    "PsdReaderPort",
    "PsdLayerInfo",
    "ArrayMathPort",
    "ArrayMathPort",
    "ImageLibraryPort",
    "LoggerPort",
    "VisualDebuggerPort",
    "AssetProviderPort",
    "FileSystemPort",
    "PsdInputPort",
    "CachePort",
    "NotificationPort",
    "DomainEvent",
    "EventCallback",
    "EventPayload",
    "MonitoringPort",
    "LogLevel",
    "RandomPort",
    "ImageProcessingPort",
    "CursorOverlayPort",
    "UiRendererPort",
    "LayerCompositorPort",
    # Capabilities
    "CoordinateMapper",
    # Entities
    "CameraEntity",
    "LayerEntity",
    "WorldEntity",
    # Value Objects / DTOs
    "BlendMode",
    "Vector2",
    "PsdLayerDTO",
    "PersistentIdentity",
    "IdentityStatus",
    "IdentityMetadata",
    "WorldId",
    "Uuid",
    "Resolution",
    "DotsPerInch",
    "Transform",
    "LayerId",
    "Opacity",
    "Angle",
    "LayerKind",
    "AdapterInfo",
    "AdapterMixin",
]
