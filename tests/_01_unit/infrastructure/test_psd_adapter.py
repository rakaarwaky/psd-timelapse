"""
Module: test_psd_adapter.py

Tujuan:
    Memverifikasi fungsionalitas `AdapterPsdTools`: validasi file, loading layer, ekstraksi metadata PSD, mapping blend mode, dan cache management.

Masalah:
    Adapter PSD adalah gerbang utama ke data layer; bug pada parsing bbox, layer ID, atau blend mode langsung merusak seluruh pipeline scripting.

Solusi:
    Menggunakan `MagicMock` untuk `PSDImage` dan file tmp sementara untuk memvalidasi setiap metode adapter secara terisolasi tanpa memerlukan file PSD nyata.
"""

from unittest.mock import MagicMock, patch

import pytest

# Module under test
from tests._00_foundation.domain_imports import (
    BLEND_MODE_MAP,
    AdapterPsdTools,
    BlendMode,
)


class TestAdapterPsdToolsInit:
    """Tests for adapter initialization."""

    def test_default_initialization(self):
        """Test adapter initializes with empty cache."""
        adapter = AdapterPsdTools()
        assert adapter._psd_cache == {}

    def test_health_check_returns_true(self):
        """Test that health_check returns True when psd-tools is available."""
        adapter = AdapterPsdTools()
        assert adapter.health_check() is True

    def test_health_check_method_exists(self):
        """Test that health_check method exists and is callable."""
        adapter = AdapterPsdTools()
        # Since psd_tools is installed, health_check returns True
        # This test verifies the method exists and works
        result = adapter.health_check()
        assert isinstance(result, bool)


class TestValidatePsd:
    """Tests for PSD validation."""

    def test_validate_nonexistent_file_returns_false(self):
        """Test that non-existent file returns False."""
        adapter = AdapterPsdTools()
        assert adapter.validate_psd("/nonexistent/path/file.psd") is False

    def test_validate_non_psd_extension_returns_false(self, tmp_path):
        """Test that non-PSD file extension returns False."""
        adapter = AdapterPsdTools()

        # Create a temporary non-PSD file
        test_file = tmp_path / "test.txt"
        test_file.write_text("not a psd")

        assert adapter.validate_psd(str(test_file)) is False

    @patch("src.infrastructure._03_external._03_storage.Adapter_PsdTools.PSDImage")
    def test_validate_valid_psd_returns_true(self, mock_psd_image, tmp_path):
        """Test that valid PSD returns True."""
        adapter = AdapterPsdTools()

        # Create mock PSD file
        test_file = tmp_path / "test.psd"
        test_file.write_bytes(b"fake psd content")

        # Mock PSDImage.open to return a valid object
        mock_psd_image.open.return_value = MagicMock()

        assert adapter.validate_psd(str(test_file)) is True
        mock_psd_image.open.assert_called_once_with(str(test_file))

    @patch("src.infrastructure._03_external._03_storage.Adapter_PsdTools.PSDImage")
    def test_validate_corrupted_psd_returns_false(self, mock_psd_image, tmp_path):
        """Test that corrupted PSD returns False."""
        adapter = AdapterPsdTools()

        test_file = tmp_path / "corrupted.psd"
        test_file.write_bytes(b"corrupted content")

        # Mock PSDImage.open to raise exception
        mock_psd_image.open.side_effect = Exception("Corrupted PSD")

        assert adapter.validate_psd(str(test_file)) is False


class TestLoadPsd:
    """Tests for loading PSD files."""

    def test_load_nonexistent_file_raises_filenotfound(self):
        """Test that loading non-existent file raises FileNotFoundError."""
        adapter = AdapterPsdTools()

        with pytest.raises(FileNotFoundError, match="PSD file not found"):
            adapter.load_psd("/nonexistent/path/file.psd")

    @patch("src.infrastructure._03_external._03_storage.Adapter_PsdTools.PSDImage")
    def test_load_psd_returns_layer_dtos(self, mock_psd_image, tmp_path):
        """Test that load_psd returns list of PsdLayerDTO."""
        adapter = AdapterPsdTools()

        test_file = tmp_path / "test.psd"
        test_file.write_bytes(b"fake psd")

        # Create mock layers
        mock_layer1 = MagicMock()
        mock_layer1.name = "Layer 1"
        mock_layer1.layer_id = 1
        mock_layer1.visible = True
        mock_layer1.opacity = 255
        mock_layer1.bbox = (0, 0, 100, 100)
        mock_layer1.is_group.return_value = False
        mock_layer1.blend_mode = MagicMock()
        mock_layer1.blend_mode.name = "NORMAL"
        mock_layer1.kind = "pixel"

        mock_layer2 = MagicMock()
        mock_layer2.name = "Layer 2"
        mock_layer2.layer_id = 2
        mock_layer2.visible = True
        mock_layer2.opacity = 200
        mock_layer2.bbox = (50, 50, 150, 150)
        mock_layer2.is_group.return_value = False
        mock_layer2.blend_mode = MagicMock()
        mock_layer2.blend_mode.name = "MULTIPLY"
        mock_layer2.kind = "pixel"

        # Mock PSD
        mock_psd = MagicMock()
        mock_psd.__iter__ = lambda self: iter([mock_layer1, mock_layer2])

        mock_psd_image.open.return_value = mock_psd

        dtos = adapter.load_psd(str(test_file))

        assert len(dtos) == 2
        assert dtos[0].name == "Layer 1"
        assert dtos[1].name == "Layer 2"

    @patch("src.infrastructure._03_external._03_storage.Adapter_PsdTools.PSDImage")
    def test_load_psd_caches_psd_object(self, mock_psd_image, tmp_path):
        """Test that load_psd caches the PSD object."""
        adapter = AdapterPsdTools()

        test_file = tmp_path / "test.psd"
        test_file.write_bytes(b"fake psd")

        mock_psd = MagicMock()
        mock_psd.__iter__ = lambda self: iter([])
        mock_psd_image.open.return_value = mock_psd

        adapter.load_psd(str(test_file))

        assert str(test_file) in adapter._psd_cache


class TestGetPsdInfo:
    """Tests for get_psd_info method."""

    def test_get_psd_info_nonexistent_file_raises_filenotfound(self):
        """Test that get_psd_info raises FileNotFoundError for missing file."""
        adapter = AdapterPsdTools()

        with pytest.raises(FileNotFoundError, match="PSD file not found"):
            adapter.get_psd_info("/nonexistent/file.psd")

    @patch("src.infrastructure._03_external._03_storage.Adapter_PsdTools.PSDImage")
    def test_get_psd_info_returns_metadata(self, mock_psd_image, tmp_path):
        """Test that get_psd_info returns correct metadata."""
        adapter = AdapterPsdTools()

        test_file = tmp_path / "test.psd"
        test_file.write_bytes(b"fake psd")

        # Mock PSD with all attributes
        mock_psd = MagicMock()
        mock_psd.width = 1920
        mock_psd.height = 1080
        mock_psd.color_mode = 3  # RGB
        mock_psd.channels = 4
        mock_psd.depth = 8
        mock_psd.descendants.return_value = [MagicMock(), MagicMock(), MagicMock()]
        mock_psd.resolution_info = None

        mock_psd_image.open.return_value = mock_psd

        info = adapter.get_psd_info(str(test_file))

        assert info["width"] == 1920
        assert info["height"] == 1080
        assert info["color_mode"] == "RGB"
        assert info["channels"] == 4
        assert info["depth"] == 8
        assert info["layer_count"] == 3
        assert info["dpi"] == 72  # Default


class TestBlendModeMapping:
    """Tests for blend mode mapping."""

    def test_blend_mode_map_contains_common_modes(self):
        """Test that common blend modes are mapped."""
        assert "norm" in BLEND_MODE_MAP
        assert "mul " in BLEND_MODE_MAP
        assert "scrn" in BLEND_MODE_MAP
        assert "over" in BLEND_MODE_MAP

    def test_get_blend_mode_returns_correct_enum(self):
        """Test that get_blend_mode returns correct BlendMode."""
        adapter = AdapterPsdTools()

        assert adapter.get_blend_mode("norm") == BlendMode.NORMAL
        assert adapter.get_blend_mode("mul ") == BlendMode.MULTIPLY
        assert adapter.get_blend_mode("scrn") == BlendMode.SCREEN
        assert adapter.get_blend_mode("over") == BlendMode.OVERLAY

    def test_get_blend_mode_unknown_returns_normal(self):
        """Test that unknown blend mode returns NORMAL."""
        adapter = AdapterPsdTools()

        assert adapter.get_blend_mode("unknown") == BlendMode.NORMAL


class TestExtractLayerImage:
    """Tests for layer image extraction."""

    def test_extract_layer_image_nonexistent_file_raises_filenotfound(self):
        """Test that extracting from non-existent file raises FileNotFoundError."""
        adapter = AdapterPsdTools()

        with pytest.raises(FileNotFoundError, match="PSD file not found"):
            adapter.extract_layer_image("/nonexistent/file.psd", "layer_1")

    def test_extract_layer_image_layer_not_found_raises_error(self, tmp_path):
        """Test that extracting non-existent layer raises ValueError."""
        adapter = AdapterPsdTools()

        test_file = tmp_path / "test.psd"
        test_file.write_bytes(b"fake psd")

        # Pre-populate cache with empty PSD
        adapter._psd_cache[str(test_file)] = MagicMock()
        adapter._psd_cache[str(test_file)].descendants.return_value = []

        with pytest.raises(ValueError, match="Layer .* not found"):
            adapter.extract_layer_image(str(test_file), "nonexistent_layer")


class TestAdapterInfo:
    """Tests for adapter info."""

    def test_get_adapter_info_returns_info(self):
        """Test that get_adapter_info returns AdapterInfo."""
        adapter = AdapterPsdTools()

        info = adapter.get_adapter_info()

        assert info.name == "PsdTools PSD Parser"
        assert info.library_name == "psd-tools"
        assert "psd_parsing" in info.capabilities
        assert "image_rasterization" in info.capabilities


class TestCacheManagement:
    """Tests for cache management."""

    def test_clear_cache_empties_cache(self):
        """Test that clear_cache empties the cache."""
        adapter = AdapterPsdTools()
        adapter._psd_cache["test_key"] = "test_value"

        adapter.clear_cache()

        assert adapter._psd_cache == {}


class TestEdgeCases:
    """Tests for edge case handling."""

    def test_extract_bbox_with_none(self):
        """Test _extract_bbox handles None bbox."""
        adapter = AdapterPsdTools()

        result = adapter._extract_bbox(None)

        assert result == (0, 0, 0, 0)

    def test_extract_bbox_with_valid_bbox(self):
        """Test _extract_bbox with valid bbox."""
        adapter = AdapterPsdTools()

        # bbox is (left, top, right, bottom)
        result = adapter._extract_bbox((10, 20, 110, 120))

        assert result == (10, 20, 100, 100)  # (left, top, width, height)

    def test_generate_layer_id_with_layer_id(self):
        """Test _generate_layer_id uses layer's layer_id if available."""
        adapter = AdapterPsdTools()

        mock_layer = MagicMock()
        mock_layer.layer_id = 42

        result = adapter._generate_layer_id(mock_layer, 0, 0)

        assert result == "layer_42"

    def test_is_text_layer_detects_text(self):
        """Test _is_text_layer detects text layers."""
        adapter = AdapterPsdTools()

        mock_text_layer = MagicMock()
        mock_text_layer.kind = "type"

        mock_pixel_layer = MagicMock()
        mock_pixel_layer.kind = "pixel"

        assert adapter._is_text_layer(mock_text_layer) is True
        assert adapter._is_text_layer(mock_pixel_layer) is False


class TestPsdLayerDTO:
    """Tests for PsdLayerDTO properties."""

    def test_dto_bounds_property(self):
        """Test PsdLayerDTO bounds property."""
        from tests._00_foundation.domain_imports import PsdLayerDTO

        dto = PsdLayerDTO(
            layer_id="test",
            name="Test",
            is_visible=True,
            left=10,
            top=20,
            width=100,
            height=200,
            opacity=255,
            blend_mode_key="norm",
        )

        assert dto.bounds == (10, 20, 100, 200)

    def test_dto_center_property(self):
        """Test PsdLayerDTO center property."""
        from tests._00_foundation.domain_imports import PsdLayerDTO

        dto = PsdLayerDTO(
            layer_id="test",
            name="Test",
            is_visible=True,
            left=0,
            top=0,
            width=100,
            height=100,
            opacity=255,
            blend_mode_key="norm",
        )

        assert dto.center == (50, 50)

    def test_dto_normalized_opacity(self):
        """Test PsdLayerDTO normalized_opacity property."""
        from tests._00_foundation.domain_imports import PsdLayerDTO

        dto = PsdLayerDTO(
            layer_id="test",
            name="Test",
            is_visible=True,
            left=0,
            top=0,
            width=100,
            height=100,
            opacity=128,  # 50% opacity
            blend_mode_key="norm",
        )

        assert abs(dto.normalized_opacity - 0.5) < 0.01
