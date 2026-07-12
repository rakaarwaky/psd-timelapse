"""
Tujuan:
    Provide unit tests for PSD and Manifest Value Objects using real Taxonomy models.
Masalah:
    Manifest serialization and asset type detection are critical for project persistence.
Solusi:
    Implement comprehensive tests for AssetType, QualityPreset, and ProjectManifest.
"""

from datetime import datetime

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    AssetType,
    ManifestLayer,
    ProjectManifest,
    QualityPreset,
)


class TestAssetType:
    @pytest.mark.parametrize(
        "ext, expected",
        [
            ("psd", AssetType.PSD),
            (".PSB", AssetType.PSD),
            ("png", AssetType.IMAGE),
            ("MP4", AssetType.VIDEO),
            ("wav", AssetType.AUDIO),
            ("ttf", AssetType.FONT),
            ("xyz", AssetType.UNKNOWN),
        ],
    )
    def test_from_extension(self, ext, expected):
        assert AssetType.from_extension(ext) == expected


class TestQualityPreset:
    def test_presets(self):
        assert QualityPreset.DRAFT.is_fast
        assert not QualityPreset.DRAFT.is_production
        assert QualityPreset.PRODUCTION.is_production
        assert not QualityPreset.PRODUCTION.is_fast

    def test_settings_content(self):
        settings = QualityPreset.HIGH.get_settings()
        assert settings["anti_aliasing"] is True
        assert settings["sample_rate"] == 8


class TestProjectManifest:
    def test_layer_creation(self):
        layer = ManifestLayer(name="Layer 1", index=0, visible=True)
        assert layer.name == "Layer 1"
        assert layer.visible is True

    def test_manifest_creation(self):
        now = datetime.now()
        manifest = ProjectManifest(
            project_id="test-123",
            created_at=now,
            updated_at=now,
            status="running",
            fps=30,
            width=1920,
            height=1080,
            total_frames=100,
        )
        assert manifest.project_id == "test-123"
        assert manifest.progress_percent == 0.0
        assert manifest.duration_seconds == pytest.approx(100 / 30)

    def test_serialization_cycle(self):
        now = datetime.now()
        layer = ManifestLayer(name="bg", index=1)
        manifest = ProjectManifest(
            project_id="cycle-test",
            created_at=now,
            updated_at=now,
            layer_details={"bg": layer},
        )

        data = manifest.to_dict()
        assert data["id"] == "cycle-test"
        assert "bg" in data["layer_details"]

        new_manifest = ProjectManifest.from_dict(data)
        assert new_manifest.project_id == manifest.project_id
        assert "bg" in new_manifest.layer_details
        assert new_manifest.layer_details["bg"].name == "bg"

    def test_touch_cloning(self):
        now = datetime.now()
        manifest = ProjectManifest(
            project_id="touch-test", created_at=now, updated_at=now
        )
        touched = manifest.calculate_touch()
        assert touched.project_id == manifest.project_id
        assert touched.updated_at >= manifest.updated_at
        assert touched is not manifest  # Should be a clone

    def test_invalid_creation(self):
        with pytest.raises(ValueError):
            ProjectManifest(
                project_id="", created_at=datetime.now(), updated_at=datetime.now()
            )
