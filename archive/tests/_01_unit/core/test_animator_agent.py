"""
Module: test_animator_director.py

Tujuan:
    Memverifikasi `AnimatorDirector.apply_animation` menginterpolasi posisi dan opacity layer dengan benar di progress 0%, 50%, dan 100%.

Masalah:
    Interpolasi animasi adalah inti dari rendering per-frame; kesalahan perhitungan lerp pada posisi atau opacity menghasilkan gerakan yang wrong atau frame yang corrupt.

Solusi:
    Menggunakan mock `LayerEntity` dan `TimelineAction` untuk memasok nilai awal/target secara terkontrol, lalu memverifikasi `RenderState` yang dihasilkan tepat di setiap titik progress.
"""

from unittest.mock import Mock

import pytest

from tests._00_foundation.domain_imports import (
    AnimatorAgent,
    LayerEntity,
    RenderState,
    TimelineAction,
    Vector2D,
)


@pytest.fixture
def mock_layer():
    layer = Mock(spec=LayerEntity)
    layer.id = "mock_layer_1"
    layer.center = Mock()
    layer.center.x = 100.0
    layer.center.y = 100.0
    layer.bounds = Mock()
    layer.bounds.width = 50.0
    layer.bounds.height = 50.0
    layer.visible = True
    layer.z_index = 5
    return layer


@pytest.fixture
def mock_action():
    action = Mock(spec=TimelineAction)
    action.target_position = Vector2D(500.0, 500.0)
    action.target_opacity = 0.5
    return action


@pytest.mark.asyncio
async def test_apply_animation_progress(mock_layer, mock_action):
    agent = AnimatorAgent()
    await agent.orchestrate(infra={"viewport_context": {"width": 1920, "height": 1080}})

    # Test 0% progress
    state_start = agent.apply_animation(mock_layer, mock_action, 0.0)
    assert isinstance(state_start, RenderState)
    assert state_start.position.x == 100.0
    assert state_start.position.y == 100.0
    assert state_start.opacity == 1.0

    # Test 50% progress
    state_mid = agent.apply_animation(mock_layer, mock_action, 0.5)
    assert state_mid.position.x == 300.0  # (100 + 500) / 2
    assert state_mid.position.y == 300.0
    assert state_mid.opacity == 0.75  # (1.0 + 0.5) / 2

    # Test 100% progress
    state_end = agent.apply_animation(mock_layer, mock_action, 1.0)
    assert state_end.position.x == 500.0
    assert state_end.position.y == 500.0
    assert state_end.opacity == 0.5
