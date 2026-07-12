"""
Tujuan:
    Verifikasi fitur UI Overlay (clean, dark, none modes) sesuai PRD.
Masalah:
    Overlay seringkali hardcoded atau tidak responsif terhadap tema.
Solusi:
    Scenario test yang memvalidasi pemilihan tema berdasarkan OverlayMode
    dan memastikan pipeline komposisi memanggil HUD renderer yang tepat.
"""

from unittest.mock import MagicMock, patch

from tests._00_foundation.domain_imports import (
    CompositorAgent,
    FrameData,
    OverlayMode,
)


def test_compositor_overlay_modes():
    """Verify themes and drawing calls for different overlay modes."""
    director = CompositorAgent()

    # Mock Infrastructure as dict to support .get()
    image_processor = MagicMock()
    infra = {
        "compositor_port": MagicMock(),
        "image_processor": image_processor,
        "world": MagicMock(),
        "viewport": MagicMock(),
        "camera": MagicMock(),
        "animation_controller": MagicMock(),
        "coordinate_mapper": MagicMock(),
    }
    infra["viewport"].resolution = (1080, 1920)

    director.wire(infra)

    # Test Data
    states = []
    # Real FrameData dataclass instance
    frame_data = FrameData(
        frame_number=1, size=(1080, 1910), data=b"base_image", timestamp=0.0
    )

    # 1. Test NONE mode
    with patch(
        "src.core._02_capabilities._03_compositor.compositor_agent.compose_viewport_frame"
    ) as mock_compose:
        mock_compose.return_value = "composed_no_hud"

        result = director.compose_frame(
            states, frame_data, overlay_mode=OverlayMode.NONE
        )

        assert result.is_ok
        assert result.unwrap().data == "composed_no_hud"
        # Should NOT have called HUD drawing (no HUDOverlay created/called)
        image_processor.draw_rectangle.assert_not_called()

    # 2. Test DARK mode
    image_processor.reset_mock()
    with patch(
        "src.core._02_capabilities._03_compositor.compositor_agent.compose_viewport_frame"
    ) as mock_compose:
        mock_compose.return_value = "composed_base"

        # We patch HUDOverlay in the director's scope
        with patch(
            "src.core._02_capabilities._03_compositor.compositor_agent.HUDOverlay"
        ) as MockHUD:
            mock_hud_inst = MagicMock()
            MockHUD.return_value = mock_hud_inst
            mock_hud_inst.calculate_render_overlay.return_value = (
                "composed_with_dark_hud"
            )

            result = director.compose_frame(
                states, frame_data, overlay_mode=OverlayMode.DARK
            )

            assert result.is_ok
            assert result.unwrap().data == "composed_with_dark_hud"

            # Verify MockHUD was called with DARK theme
            args, kwargs = MockHUD.call_args
            theme = kwargs.get("theme")
            assert theme is not None
            # DARK theme should have dark primary color (e.g. 30, 30, 30)
            assert theme.primary_color[0] < 50

    # 3. Test CLEAN mode (Light theme)
    image_processor.reset_mock()
    with patch(
        "src.core._02_capabilities._03_compositor.compositor_agent.compose_viewport_frame"
    ) as mock_compose:
        mock_compose.return_value = "composed_base"

        with patch(
            "src.core._02_capabilities._03_compositor.compositor_agent.HUDOverlay"
        ) as MockHUD:
            mock_hud_inst = MagicMock()
            MockHUD.return_value = mock_hud_inst
            mock_hud_inst.calculate_render_overlay.return_value = (
                "composed_with_clean_hud"
            )

            result = director.compose_frame(
                states, frame_data, overlay_mode=OverlayMode.CLEAN
            )

            assert result.is_ok
            assert result.unwrap().data == "composed_with_clean_hud"

            # Verify MockHUD was called with CLEAN/Light theme
            args, kwargs = MockHUD.call_args
            theme = kwargs.get("theme")
            assert theme is not None
            # CLEAN/Light theme should have light primary color (e.g. 240, 240, 240)
            assert theme.primary_color[0] > 200
