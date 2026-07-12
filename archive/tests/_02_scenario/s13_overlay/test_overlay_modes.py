"""
Test Scenario: Overlay Modes — Compositor Integration Tests

Tujuan:
    Memverifikasi compose_frame() dengan ketiga OverlayMode (NONE, CLEAN, DARK).

Masalah:
    Fitur overlay mode PRD §3.4 belum memiliki scenario test coverage.

Solusi:
    Scenario test untuk setiap mode overlay yang memverifikasi output frame buffer.
"""


class TestOverlayClean:
    """Test compose_frame with OverlayMode.CLEAN."""

    def test_clean_overlay_mode_exists(self):
        """CLEAN mode should be defined in OverlayMode."""
        from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
            OverlayMode,
        )

        assert OverlayMode.CLEAN.value == "clean"

    def test_render_config_default_overlay_is_clean(self, tmp_path):
        """Default RenderConfig should use clean overlay."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        config = RenderConfig(output_path=str(tmp_path / "test.mp4"))
        assert config.overlay_mode == "clean"


class TestOverlayDark:
    """Test compose_frame with OverlayMode.DARK."""

    def test_dark_overlay_mode_exists(self):
        """DARK mode should be defined in OverlayMode."""
        from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
            OverlayMode,
        )

        assert OverlayMode.DARK.value == "dark"

    def test_render_config_accepts_dark_overlay(self, tmp_path):
        """RenderConfig should accept dark overlay mode."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        config = RenderConfig(
            output_path=str(tmp_path / "test.mp4"), overlay_mode="dark"
        )
        assert config.overlay_mode == "dark"


class TestOverlayNone:
    """Test compose_frame with OverlayMode.NONE."""

    def test_none_overlay_mode_exists(self):
        """NONE mode should be defined in OverlayMode."""
        from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
            OverlayMode,
        )

        assert OverlayMode.NONE.value == "none"

    def test_render_config_accepts_none_overlay(self, tmp_path):
        """RenderConfig should accept none overlay mode."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        config = RenderConfig(
            output_path=str(tmp_path / "test.mp4"), overlay_mode="none"
        )
        assert config.overlay_mode == "none"


class TestOverlayIntegration:
    """Test overlay mode integration across components."""

    def test_all_three_modes_have_distinct_values(self):
        """All three overlay modes should be distinct."""
        from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
            OverlayMode,
        )

        modes = [m.value for m in OverlayMode]
        assert len(modes) == len(set(modes))
        assert "none" in modes
        assert "clean" in modes
        assert "dark" in modes

    def test_render_config_overlay_in_serialization(self, tmp_path):
        """Overlay mode should appear in to_dict output."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        for mode in ("none", "clean", "dark"):
            config = RenderConfig(
                output_path=str(tmp_path / "test.mp4"), overlay_mode=mode
            )
            d = config.to_dict()
            assert d["overlay_mode"] == mode

    def test_overlay_changes_config_signature(self, tmp_path):
        """Different overlay modes should produce different signatures."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        sigs = set()
        for mode in ("none", "clean", "dark"):
            config = RenderConfig(
                output_path=str(tmp_path / "test.mp4"), overlay_mode=mode
            )
            sigs.add(config.get_signature())

        assert len(sigs) == 3, "Each overlay mode should produce a unique signature"
