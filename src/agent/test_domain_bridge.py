"""
Module: test_domain_bridge.py

Tujuan:
    Menyediakan surface import testing yang aman untuk unit/integration test.

Masalah:
    Test dilarang mengimpor langsung `src.core` dan `src.infrastructure` agar boundary bootstrap tetap terjaga.

Solusi:
    Re-export symbol domain/infrastructure yang dibutuhkan test melalui layer `src.bootstrap._03_testing`.
"""

from src.core._01_taxonomy._01_value_objects._00_primitives.byte_size import ByteSize
from src.core._01_taxonomy._01_value_objects._00_primitives.file_path import FilePath
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    AssetId,
    LayerId,
    Uuid,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identity_status import (
    IdentityStatus,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Point2D,
    Vector2D,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.visual import (
    BlendMode,
    Resolution,
    VisualPassType,
)
from src.core._01_taxonomy._01_value_objects._01_geometry.angle import Angle
from src.core._01_taxonomy._01_value_objects._01_geometry.rect_value import Rect2D
from src.core._01_taxonomy._01_value_objects._01_geometry.size import Size
from src.core._01_taxonomy._01_value_objects._01_geometry.transform import Transform2D
from src.core._01_taxonomy._01_value_objects._02_visual.blend_mode import (
    BlendModeCatalog,
)
from src.core._01_taxonomy._01_value_objects._02_visual.color import Color
from src.core._01_taxonomy._01_value_objects._02_visual.opacity_value import Opacity
from src.core._01_taxonomy._01_value_objects._02_visual.z_order import ZLayer
from src.core._01_taxonomy._01_value_objects._03_spatial.coordinate import (
    SpatialCoordinate,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.dpi import DotsPerInch
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    BoundingBox,
    SpatialDimension,
    Viewport,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.duration import Duration
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_curve_value import (
    EasingCurve,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_type import EasingType
from src.core._01_taxonomy._01_value_objects._04_temporal.frame_rate import FrameRate
from src.core._01_taxonomy._01_value_objects._05_psd.asset_type import AssetType
from src.core._01_taxonomy._01_value_objects._06_narrative.content_type import (
    ContentType,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.project_manifest import (
    ManifestLayer,
    ProjectManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.quality_preset import (
    QualityPreset,
)
from src.core._01_taxonomy._01_value_objects._09_animation.layer_anim_state import (
    LayerAnimState,
)
from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    IdentityMetadata,
    PersistentIdentity,
)
from src.core._01_taxonomy._02_entities._02_asset.entity import AssetEntity
from src.core._01_taxonomy._02_entities._03_layer.visual_layer import VisualLayer
from src.core._01_taxonomy._02_entities._06_animator.entity import AnimatorEntity
from src.core._01_taxonomy._03_aggregates._00_world._00_World_Base import (
    WorldEntityBase,
)
from src.infrastructure._02_persistence._03_orm.models.base import Base
from src.infrastructure._02_persistence._03_orm.models.project import ProjectModel
from src.infrastructure._02_persistence._03_orm.models.render_job import RenderJobModel
from src.infrastructure._03_external._05_communication.Adapter_StdLogger import (
    AdapterStdLogger,
)
from src.infrastructure._03_external._05_communication.Adapter_SystemRandom import (
    Adapter_SystemRandom,
)
from src.infrastructure._03_external._05_communication.Adapter_SystemTime import (
    AdapterSystemTime,
)
from src.infrastructure._04_messaging._01_bus.in_memory_bus import InMemoryEventBus
from src.infrastructure._04_messaging._01_bus.interfaces import EventPayload
from src.infrastructure._05_filesystem.providers.local import LocalStorageProvider
from src.infrastructure._05_filesystem.providers.s3 import S3StorageProvider

__all__ = [
    "AdapterStdLogger",
    "AdapterSystemTime",
    "Adapter_SystemRandom",
    "Angle",
    "AnimatorEntity",
    "AssetEntity",
    "AssetId",
    "AssetType",
    "Base",
    "BlendMode",
    "BlendModeCatalog",
    "BoundingBox",
    "ByteSize",
    "Color",
    "ContentType",
    "DotsPerInch",
    "Duration",
    "EventPayload",
    "EasingCurve",
    "EasingType",
    "FilePath",
    "FrameRate",
    "IdentityMetadata",
    "IdentityStatus",
    "LayerAnimState",
    "LayerId",
    "LocalStorageProvider",
    "ManifestLayer",
    "Opacity",
    "PersistentIdentity",
    "Point2D",
    "ProjectManifest",
    "ProjectModel",
    "QualityPreset",
    "Rect2D",
    "RenderJobModel",
    "Resolution",
    "S3StorageProvider",
    "Size",
    "SpatialCoordinate",
    "SpatialDimension",
    "Transform2D",
    "Uuid",
    "Vector2D",
    "Viewport",
    "VisualLayer",
    "VisualPassType",
    "WorldEntityBase",
    "WorldId",
    "ZLayer",
    "InMemoryEventBus",
]
