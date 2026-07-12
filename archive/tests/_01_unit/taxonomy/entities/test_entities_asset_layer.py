"""
Tujuan:
    Provide unit tests for Asset and Layer Entities using real Taxonomy models.
Masalah:
    Entities manage complex state and lifecycle that must be predictable across render nodes.
Solusi:
    Implement comprehensive tests for AssetEntity and VisualLayer.
"""

from src.bootstrap._03_testing.test_domain_bridge import (
    AssetEntity,
    AssetId,
    AssetType,
    ByteSize,
    ContentType,
    FilePath,
    LayerId,
    Opacity,
    SpatialDimension,
    VisualLayer,
    WorldId,
    ZLayer,
)


class TestAssetEntity:
    def test_asset_properties(self):
        asset = AssetEntity(
            world_id=WorldId("w1"),
            filepath=FilePath("test.psd"),
            asset_type=AssetType.PSD,
            asset_id=AssetId("a1"),
            dimensions=SpatialDimension(100, 100, 0, "px"),
            file_size=ByteSize(1024),
        )
        assert asset.filename == "test.psd"
        assert asset.extension == ".psd"
        assert asset.width == 100
        assert asset.aspect_ratio == 1.0
        assert not asset.is_loaded

    def test_serialization_cycle(self):
        asset = AssetEntity(
            world_id=WorldId("w2"),
            filepath=FilePath("/path/to/img.png"),
            asset_type=AssetType.IMAGE,
            asset_id=AssetId("a2"),
        )
        data = asset.to_dict()
        assert data["id"] == "a2"

        # Test Base class from_dict (entity.py doesn't override from_dict yet, uses base)
        # Actually AssetEntityBase has from_dict
        new_asset = AssetEntity.from_dict(data)
        assert new_asset.asset_id == asset.asset_id
        assert new_asset.filepath.value == "/path/to/img.png"


class TestVisualLayer:
    def test_layer_properties(self):
        layer = VisualLayer(
            layer_id=LayerId("l1"),
            name="Top Layer",
            z_layer=ZLayer.CONTENT,
            opacity=Opacity(0.5),
        )
        assert layer.name == "Top Layer"
        assert layer.is_visible
        assert layer.opacity.value == 0.5

    def test_serialization_cycle(self):
        layer = VisualLayer(
            layer_id=LayerId("l2"),
            name="BG",
            z_layer=ZLayer.BACKGROUND,
            content_type=ContentType.BACKGROUND,
            children=[LayerId("l2_sub")],
        )
        data = layer.to_dict()
        assert data["name"] == "BG"
        assert data["z"] == ZLayer.BACKGROUND.value
        assert "l2_sub" in data["children"]

        new_layer = VisualLayer.from_dict(data)
        assert new_layer.layer_id == layer.layer_id
        assert new_layer.content_type == ContentType.BACKGROUND
        assert LayerId("l2_sub") in new_layer.children
