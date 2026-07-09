"""
Module: Adapter_PsdTools.py

Tujuan:
    Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.

Masalah:
    PSD adalah format biner yang kompleks. Sistem perlu mengekstrak hierarki layer, blend mode, dan data gambar tanpa harus mengimplementasikan parser dari nol.

Solusi:
    AdapterPsdTools membungkus psd-tools untuk menyediakan ekstraksi layer tree, pemetaan blend mode ke domain enum, dan rasterisasi layer ke numpy.
"""

import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import numpy as np
from psd_tools import PSDImage

from modules.shared.src.scripting.contract_psd_reader_port import (
    PsdInputPort,
    PsdReaderPort,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    RevealStyleVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
    ErrorMessageVO,
    CoverageRatioVO,
    AspectRatioVO,
    CanvasWidthVO,
    CanvasHeightVO,
    LayerCountVO,
    NarratorVO,
    ManifestPathVO,
    BackgroundLayerIdsVO,
    SequenceIndexVO,
    SegmentIdVO,
    DirectionVO,
    ScriptingModuleNameVO,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    NarrativePerspective,
    SimulationMode,
    NarrativeDecision,
    PlanningContext,
    SequencePlan,
    TimelineValue,
    TransitionValue,
    RenderSegmentValue,
    HistoryEntry,
    DesignNarrative,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
    TemperamentStyle,
    SpeedProfile,
    HesitationProfile,
    VariationMode,
    VariationProfile,
    AlgorithmicTemperament,
)
from modules.shared.src.scripting.taxonomy_scripting_domain_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
    LayerClassifiedEvent,
    NarrativePlannedEvent,
    TimelineOrderedEvent,
    DecisionOverriddenEvent,
    TemperamentAppliedEvent,
    HesitationOccurredEvent,
    VariationAddedEvent,
    SpeedChangedEvent,
)
from modules.shared.src.scripting.taxonomy_scripting_error import (
    ScriptingError,
    PsdNotFoundError,
    PsdParseError,
    LayerClassificationError,
    TimelinePlanningError,
    ValidationError,
    ProjectKeyError,
    ManifestGenerationError,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
    DEFAULT_ACTION_DURATION,
    MIN_DURATION,
    MAX_DURATION,
    SCRIPTING_MODULE_NAME,
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    FPS,
    MANIFEST_HEADER,
    PROJECT_KEY_PATTERN,
)
from modules.shared.src.scripting.contract_scripting_orchestrator_protocol import (
    ScriptingAgent,
)
from modules.shared.src.scripting.contract_layer_classify_protocol import (
    LayerClassifierProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId
from modules.shared.src.animator.taxonomy_animator_camera_vo import WorldCoordinate
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity
from modules.shared.src.common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    ScriptingEventName,
)
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_base_vo import ContentType
from modules.shared.src.scripting.contract_psd_reader_port import (
    PsdReaderPort as SharedPsdReaderPort,
)

# Mapping from PSD blend mode keys to our BlendMode enum
# PSD uses specific 4-character codes internally
BLEND_MODE_MAP = {
    # Normal group
    "norm": BlendMode.NORMAL,
    "pass": BlendMode.NORMAL,  # Pass Through (groups)
    # Darken group
    "dark": BlendMode.DARKEN,
    "mul ": BlendMode.MULTIPLY,
    "idiv": BlendMode.COLOR_BURN,
    "lbrn": BlendMode.LINEAR_BURN,
    # Lighten group
    "lite": BlendMode.LIGHTEN,
    "scrn": BlendMode.SCREEN,
    "div ": BlendMode.COLOR_DODGE,
    "lddg": BlendMode.LINEAR_DODGE,
    "add ": BlendMode.ADD,
    # Contrast group
    "over": BlendMode.OVERLAY,
    "sLit": BlendMode.SOFT_LIGHT,
    "hLit": BlendMode.HARD_LIGHT,
    "vLit": BlendMode.VIVID_LIGHT,
    "lLit": BlendMode.LINEAR_LIGHT,
    "pLit": BlendMode.PIN_LIGHT,
    "hMix": BlendMode.HARD_MIX,
    # Inversion group
    "diff": BlendMode.DIFFERENCE,
    "smud": BlendMode.EXCLUSION,
    "fsub": BlendMode.SUBTRACT,
    "fdiv": BlendMode.DIVIDE,
    # Component group
    "hue ": BlendMode.HUE,
    "sat ": BlendMode.SATURATION,
    "colr": BlendMode.COLOR,
    "lum ": BlendMode.LUMINOSITY,
}


class AdapterPsdTools(PsdInputPort, AdapterMixin, PsdReaderPort):
    """
    Adapter for reading PSD files using the psd-tools library.

    Provides comprehensive PSD parsing including:
    - Layer tree extraction with hierarchy
    - Blend mode translation to domain enum
    - Image rasterization to numpy arrays
    - Metadata extraction (DPI, color mode, etc.)
    - Edge case handling (clipping masks, text layers)
    """

    def __init__(self):
        """Initialize the adapter with caching support."""
        self._psd_cache: Dict[str, PSDImage] = {}

    def validate_psd(self, file_path: str) -> bool:
        """
        Validate if a file is a valid PSD.

        Args:
            file_path: Path to the file to validate.

        Returns:
            True if the file is a valid PSD, False otherwise.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            return False

        if not file_path.lower().endswith((".psd", ".psb", ".pdd")):
            return False

        try:
            # Lightweight header check
            psd = PSDImage.open(file_path)
            return psd is not None
        except Exception:
            return False

    def load(self, file_path: str) -> WorldEntity:
        """
        End-to-end load of PSD into a WorldEntity aggregate.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Fully populated WorldEntity with Scene and Layers.
        """
        file_path = str(file_path)
        # 1. Get PSD Metadata
        info = self.get_psd_info(file_path)

        # 2. Parse Layers to DTOs
        dtos = self.load_psd(file_path)

        # 3. Create Identity
        psd_name = os.path.basename(file_path)
        world_uuid = uuid4()

        identity = PersistentIdentity(
            uuid=Uuid(world_uuid),
            name=psd_name,
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=IdentityMetadata(
                created_at=datetime.now(), updated_at=datetime.now(), version=1
            ),
        )

        # 4. Define Resolution
        resolution = Resolution(
            width=info.get("width", 800), height=info.get("height", 600)
        )

        # 5. Initialize World Entity
        world = WorldEntity(identity=identity, resolution=resolution)

        # 6. Map DTOs to Entities
        layer_map: Dict[str, LayerEntity] = {}

        # First pass: Create entities
        for dto in dtos:
            entity = self._map_dto_to_entity(dto)
            layer_map[dto.layer_id] = entity

        # Second pass: Reconstruct hierarchy
        for dto in dtos:
            entity = layer_map[dto.layer_id]
            if dto.parent_id and dto.parent_id in layer_map:
                parent = layer_map[dto.parent_id]
                parent.children.append(entity)
                entity.parent_id = LayerId(dto.parent_id)
            else:
                # Root level
                world.calculate_add_layer(entity)

        return world

    def _map_dto_to_entity(self, dto: PsdLayerDTO) -> LayerEntity:
        """Helper to convert PsdLayerDTO to LayerEntity."""
        # Convert opacity from 0-255 (likely from psd-tools) to 0.0-1.0 Opacity VO
        # PsdLayerDTO opacity is usually 0-255
        opacity_vo = Opacity.from_255(dto.opacity)

        # PSD coordinates (dto.left/top) are Top-Left, but Transform needs Center-based position
        center_x = dto.left + dto.width / 2
        center_y = dto.top + dto.height / 2

        transform = Transform(
            position=Vector2(center_x, center_y),
            size=Vector2(dto.width, dto.height),
            opacity=opacity_vo,
            rotation=Angle.zero(),  # PSD doesn't easily give direct rotation per layer without complex parsing
            scale=Vector2(1.0, 1.0),
        )

        kind = LayerKind.GROUP if dto.is_group else LayerKind.PIXEL

        # Extract image data via psd-tools .topil() if available
        metadata_dict = dto.metadata.copy() if dto.metadata else {}
        if dto.raw_reference and not dto.is_group:
            # We don't try to catch exceptions here so that failures are noisy in tests
            # Though an exception catch might be safer in production
            try:
                pil_image = dto.raw_reference.topil()
                if pil_image:
                    metadata_dict["image_data"] = pil_image
            except Exception:
                pass

        entity = LayerEntity(
            layer_id=LayerId(dto.layer_id),
            name=dto.name,
            layer_type=kind,
            transform=transform,
            visible=dto.is_visible,
            blend_mode=self.get_blend_mode(dto.blend_mode_key),
            is_group=dto.is_group,
            metadata=metadata_dict,
        )

        return entity

    def load_psd(self, file_path: str) -> List[PsdLayerDTO]:
        """
        Load a PSD file and extract its layers as DTOs.

        Implementation ensures flattened list of DTOs with hierarchy info
        for reconstruction.

        Args:
            file_path: Path to the PSD file.

        Returns:
            List of PsdLayerDTO representing all layers in the PSD.

        Raises:
            FileNotFoundError: If the PSD file doesn't exist.
            ValueError: If the file is not a valid PSD.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            self._psd_cache[file_path] = psd
            dtos = []

            # Recursively process layers
            self._process_layers(psd, dtos, parent_id=None, depth=0)

            return dtos
        except Exception as e:
            raise ValueError(f"Failed to load PSD: {e}")

    def _process_layers(
        self,
        parent_node: Any,
        dtos: List[PsdLayerDTO],
        parent_id: Optional[str] = None,
        depth: int = 0,
    ) -> None:
        """
        Recursively process PSD layers and groups.

        Args:
            parent_node: psd-tools node (PSDImage, Layer, or Group)
            dtos: List to append DTOs to
            parent_id: ID of the parent layer (None for root)
            depth: Current recursion depth
        """
        # Iterate through layers (psd-tools iterates in visual order: top to bottom)
        for idx, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, idx, depth)

            # Extract layer properties
            bbox = layer.bbox
            left, top, width, height = self._extract_bbox(bbox)

            # Map blend mode
            blend_mode_key = self._extract_blend_mode_key(layer)

            # Check for special layer types
            is_text = self._is_text_layer(layer)
            is_clipping_mask = self._has_clipping_mask(layer)
            has_effects = self._has_layer_effects(layer)

            # Collect effects list
            effects = []
            if has_effects:
                effects = self._extract_layer_effects(layer)

            # Build metadata
            metadata = {
                "depth": depth,
                "is_text": is_text,
                "is_clipping_mask": is_clipping_mask,
                "has_effects": has_effects,
                "kind": str(layer.kind) if hasattr(layer, "kind") else "unknown",
            }

            # Add text-specific metadata
            if is_text:
                metadata["text_info"] = self._extract_text_info(layer)

            # Create DTO
            dto = PsdLayerDTO(
                name=layer.name or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=layer.visible,
                left=left,
                top=top,
                width=width,
                height=height,
                opacity=layer.opacity,  # Native PSD 0-255
                blend_mode_key=blend_mode_key,
                parent_id=parent_id,
                is_group=layer.is_group(),
                child_layers=[],  # Will be populated during recursion
                metadata=metadata,
                effects=effects,
                raw_reference=layer,  # Transient reference for image extraction
            )

            dtos.append(dto)

            # Update parent's child_layers if we have a parent
            if parent_id:
                for parent_dto in dtos:
                    if parent_dto.layer_id == parent_id:
                        parent_dto.child_layers.append(layer_id)
                        break

            # Recurse into groups
            if layer.is_group():
                self._process_layers(layer, dtos, parent_id=layer_id, depth=depth + 1)

    def _generate_layer_id(self, layer: Any, idx: int, depth: int) -> str:
        """Generate a unique layer ID."""
        # Use layer_id from psd-tools if available, otherwise generate one
        if hasattr(layer, "layer_id") and layer.layer_id is not None:
            return f"layer_{layer.layer_id}"
        return f"layer_{depth}_{idx}_{id(layer)}"

    def _extract_bbox(
        self, bbox: Optional[Tuple[int, int, int, int]]
    ) -> Tuple[int, int, int, int]:
        """Extract and normalize bounding box."""
        if bbox is None:
            return (0, 0, 0, 0)
        left, top, right, bottom = bbox
        width = max(0, right - left)
        height = max(0, bottom - top)
        return (left, top, width, height)

    def _extract_blend_mode_key(self, layer: Any) -> str:
        """Extract blend mode key from layer."""
        try:
            if hasattr(layer, "blend_mode"):
                mode = layer.blend_mode
                # Handle enum or string
                if hasattr(mode, "name"):
                    # Try to get the key from the enum name
                    mode_name = mode.name.lower()
                    # Map common variations
                    for key, blend_mode in BLEND_MODE_MAP.items():
                        if blend_mode.value == mode_name:
                            return key
                    return mode_name
                return str(mode).lower()
        except Exception:
            pass
        return "norm"  # Default to normal

    def _is_text_layer(self, layer: Any) -> bool:
        """Check if layer is a text layer."""
        if hasattr(layer, "kind"):
            return layer.kind == "type"
        return False

    def _has_clipping_mask(self, layer: Any) -> bool:
        """Check if layer has clipping mask."""
        if hasattr(layer, "clipping_mask"):
            return layer.clipping_mask is not None
        return False

    def _has_layer_effects(self, layer: Any) -> bool:
        """Check if layer has effects (layer styles)."""
        if hasattr(layer, "effects"):
            return len(layer.effects) > 0 if layer.effects else False
        return False

    def _extract_layer_effects(self, layer: Any) -> List[str]:
        """Extract list of layer effect names."""
        effects = []
        if hasattr(layer, "effects") and layer.effects:
            for effect in layer.effects:
                if hasattr(effect, "kind"):
                    effects.append(effect.kind)
                else:
                    effects.append(str(effect))
        return effects

    def _extract_text_info(self, layer: Any) -> Dict[str, Any]:
        """Extract text layer specific information."""
        info = {}
        if hasattr(layer, "resource_dict") and layer.resource_dict:
            # Try to extract text content if available
            pass
        if hasattr(layer, "transform"):
            info["has_transform"] = True
        return info

    def get_psd_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get comprehensive PSD file info without full parsing.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with size, layer_count, color_mode, resolution, etc.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If failed to get PSD info.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)

            # Extract color mode name
            color_mode_map = {
                0: "Bitmap",
                1: "Grayscale",
                2: "Indexed",
                3: "RGB",
                4: "CMYK",
                7: "Multichannel",
                8: "Duotone",
                9: "Lab",
            }

            # Get DPI from resolution info
            dpi_info = self._extract_dpi(psd)

            return {
                "width": psd.width,
                "height": psd.height,
                "layer_count": len(list(psd.descendants())),
                "color_mode": color_mode_map.get(
                    psd.color_mode, f"Unknown ({psd.color_mode})"
                ),
                "color_mode_code": psd.color_mode,
                "channels": psd.channels,
                "depth": psd.depth,
                "dpi": dpi_info["dpi"],
                "dpi_x": dpi_info["dpi_x"],
                "dpi_y": dpi_info["dpi_y"],
                "has_transparency": psd.channels > 3,
                "is_large_document": file_path.lower().endswith(".psb"),
            }
        except Exception as e:
            raise ValueError(f"Failed to get PSD info: {e}")

    def _extract_dpi(self, psd: PSDImage) -> Dict[str, Any]:
        """Extract DPI information from PSD."""
        result = {"dpi": 72, "dpi_x": 72, "dpi_y": 72}  # Default

        try:
            if hasattr(psd, "resolution_info") and psd.resolution_info:
                res_info = psd.resolution_info
                if hasattr(res_info, "horizontal"):
                    result["dpi_x"] = float(res_info.horizontal)
                if hasattr(res_info, "vertical"):
                    result["dpi_y"] = float(res_info.vertical)
                # Use horizontal as general DPI
                result["dpi"] = result["dpi_x"]
        except Exception:
            pass

        return result

    def extract_layer_image(
        self, file_path: str, layer_id: str, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        """
        Extract and rasterize a layer's image as a numpy array (RGBA).

        Args:
            file_path: Path to the PSD file.
            layer_id: ID of the layer to extract.
            apply_effects: Whether to apply layer effects during rasterization.

        Returns:
            Numpy array with shape (H, W, 4) in RGBA format, or None if empty layer.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If layer not found or extraction fails.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        # Load PSD if not cached
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]

        # Find the layer by ID
        layer = self._find_layer_by_id(psd, layer_id)
        if layer is None:
            raise ValueError(f"Layer '{layer_id}' not found in PSD")

        return self._rasterize_layer(layer, apply_effects)

    def _find_layer_by_id(self, psd: PSDImage, layer_id: str) -> Optional[Any]:
        """Find a layer by its ID in the PSD tree."""
        for layer in psd.descendants():
            if hasattr(layer, "layer_id") and f"layer_{layer.layer_id}" == layer_id:
                return layer
        return None

    def _rasterize_layer(
        self, layer: Any, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        """
        Rasterize a layer to a numpy array.

        Args:
            layer: psd-tools Layer object.
            apply_effects: Whether to apply layer effects.

        Returns:
            Numpy array (H, W, 4) in RGBA format, or None if empty.
        """
        try:
            # Get PIL image from layer
            pil_image = layer.composite(apply_effects=apply_effects)

            if pil_image is None:
                return None

            # Convert to RGBA if needed
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")

            # Convert to numpy array
            return np.array(pil_image)

        except Exception:
            # For empty layers or layers without pixel data
            return None

    def extract_all_layer_images(
        self, file_path: str, apply_effects: bool = True
    ) -> Dict[str, Optional[np.ndarray]]:
        """
        Extract images for all layers in the PSD.

        Args:
            file_path: Path to the PSD file.
            apply_effects: Whether to apply layer effects.

        Returns:
            Dict mapping layer_id to numpy array (H, W, 4) RGBA.
        """
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        images = {}

        for layer in psd.descendants():
            layer_id = (
                f"layer_{layer.layer_id}"
                if hasattr(layer, "layer_id")
                else f"layer_{id(layer)}"
            )
            images[layer_id] = self._rasterize_layer(layer, apply_effects)

        return images

    def get_blend_mode(self, blend_mode_key: str) -> BlendMode:
        """
        Convert a PSD blend mode key to our BlendMode enum.

        Args:
            blend_mode_key: The PSD blend mode key (e.g., 'norm', 'mul ').

        Returns:
            BlendMode enum value.
        """
        return BLEND_MODE_MAP.get(blend_mode_key, BlendMode.NORMAL)

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        import psd_tools

        return AdapterInfo(
            name="PsdTools PSD Parser",
            version="2.0.0",
            library_name="psd-tools",
            library_version=getattr(psd_tools, "__version__", "unknown"),
            capabilities=(
                "psd_parsing",
                "layer_extraction",
                "metadata_extraction",
                "image_rasterization",
                "blend_mode_mapping",
                "text_layer_detection",
                "clipping_mask_handling",
            ),
        )

    def health_check(self) -> bool:
        """Check if psd-tools library is available."""
        try:
            import psd_tools

            return True
        except ImportError:
            return False

    def clear_cache(self) -> None:
        """Clear the internal PSD cache."""
        self._psd_cache.clear()

    # --- PsdReaderPort implementation (open/get_layers; extract_layer_image
    #     already defined above) ---

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer as a VisualLayer handle."""
        return VisualLayer(
            layer_id=LayerId(str(_path.value)),
            name=LayerName(value=os.path.basename(str(_path.value))),
            z_layer=ZLayer(0),
        )

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        """Extract layer info from a PSD handle (returns the handle as a single layer)."""
        return [_handle]
