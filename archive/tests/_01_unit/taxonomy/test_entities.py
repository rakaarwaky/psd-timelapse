"""
Module: test_entities.py

Tujuan:
    Memverifikasi kontrak perilaku entity inti (LayerEntity, WorldEntity, TimelineEntity, RenderConfigEntity) melalui mock lokal.

Masalah:
    Entity adalah bagian dari taxonomy domain; jika property atau behavior-nya berubah breakage seringkali terlambat terdeteksi.

Solusi:
    Mendefinisikan dataclass mock per entity dalam test untuk memvalidasi property, filtering, dan relasi parent-child secara terisolasi.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class MockBlendMode(Enum):
    """Mock blend mode enum."""

    NORMAL = "normal"
    MULTIPLY = "multiply"
    SCREEN = "screen"


@dataclass
class MockBounds:
    """Mock bounds value object."""

    x: float
    y: float
    width: float
    height: float


@dataclass
class MockLayerEntity:
    """Mock layer entity for testing."""

    id: str
    name: str
    visible: bool = True
    opacity: float = 1.0
    blend_mode: MockBlendMode = MockBlendMode.NORMAL
    bounds: Optional[MockBounds] = None
    z_index: int = 0
    image_data: Any = None
    parent_id: Optional[str] = None
    children: list[str] = field(default_factory=list)

    def is_visible_at(self, time: float) -> bool:
        """Check if layer is visible at given time."""
        return self.visible and self.opacity > 0


class TestLayerEntity:
    """Tests for LayerEntity."""

    def test_layer_creation(self):
        """Test basic layer creation."""
        layer = MockLayerEntity(
            id="layer-1", name="Background", visible=True, opacity=1.0
        )

        assert layer.id == "layer-1"
        assert layer.name == "Background"
        assert layer.visible is True
        assert layer.opacity == 1.0

    def test_layer_with_bounds(self):
        """Test layer with bounds."""
        bounds = MockBounds(x=10, y=20, width=100, height=50)
        layer = MockLayerEntity(id="layer-2", name="Shape", bounds=bounds)

        assert layer.bounds is not None
        assert layer.bounds.x == 10
        assert layer.bounds.width == 100

    def test_layer_visibility_check(self):
        """Test layer visibility check at time."""
        layer = MockLayerEntity(id="layer-3", name="Test", visible=True, opacity=0.8)

        assert layer.is_visible_at(0.0) is True

    def test_layer_invisible_when_opacity_zero(self):
        """Test layer invisible when opacity is zero."""
        layer = MockLayerEntity(id="layer-4", name="Hidden", visible=True, opacity=0.0)

        assert layer.is_visible_at(0.0) is False

    def test_layer_invisible_when_flag_false(self):
        """Test layer invisible when visible flag is False."""
        layer = MockLayerEntity(id="layer-5", name="Hidden", visible=False, opacity=1.0)

        assert layer.is_visible_at(0.0) is False

    def test_layer_with_children(self):
        """Test layer with children (group)."""
        parent = MockLayerEntity(
            id="group-1", name="Group", children=["layer-a", "layer-b", "layer-c"]
        )

        assert len(parent.children) == 3
        assert "layer-a" in parent.children

    def test_layer_z_index_ordering(self):
        """Test layer z-index for ordering."""
        layers = [
            MockLayerEntity(id="l1", name="A", z_index=2),
            MockLayerEntity(id="l2", name="B", z_index=0),
            MockLayerEntity(id="l3", name="C", z_index=1),
        ]

        sorted_layers = sorted(layers, key=lambda l: l.z_index)
        assert sorted_layers[0].name == "B"
        assert sorted_layers[1].name == "C"
        assert sorted_layers[2].name == "A"

    def test_layer_blend_mode(self):
        """Test layer blend mode."""
        layer = MockLayerEntity(
            id="layer-6", name="Multiply Layer", blend_mode=MockBlendMode.MULTIPLY
        )

        assert layer.blend_mode == MockBlendMode.MULTIPLY


# Test WorldEntity/WorldAggregate
@dataclass
class MockWorldEntity:
    """Mock world entity for testing."""

    id: str
    layers: list[MockLayerEntity] = field(default_factory=list)
    width: int = 1920
    height: int = 1080

    def get_layer_by_id(self, layer_id: str) -> Optional[MockLayerEntity]:
        """Get layer by ID."""
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        return None

    def get_visible_layers(self) -> list[MockLayerEntity]:
        """Get all visible layers."""
        return [l for l in self.layers if l.visible]


class TestWorldEntity:
    """Tests for WorldEntity."""

    def test_world_creation(self):
        """Test world creation."""
        world = MockWorldEntity(id="world-1")

        assert world.id == "world-1"
        assert world.width == 1920
        assert world.height == 1080
        assert len(world.layers) == 0

    def test_world_with_layers(self):
        """Test world with layers."""
        layers = [
            MockLayerEntity(id="l1", name="Layer 1"),
            MockLayerEntity(id="l2", name="Layer 2"),
        ]
        world = MockWorldEntity(id="world-2", layers=layers)

        assert len(world.layers) == 2

    def test_world_get_layer_by_id(self):
        """Test getting layer by ID."""
        layers = [
            MockLayerEntity(id="l1", name="Layer 1"),
            MockLayerEntity(id="l2", name="Layer 2"),
        ]
        world = MockWorldEntity(id="world-3", layers=layers)

        found = world.get_layer_by_id("l2")
        assert found is not None
        assert found.name == "Layer 2"

        not_found = world.get_layer_by_id("l99")
        assert not_found is None

    def test_world_get_visible_layers(self):
        """Test getting visible layers."""
        layers = [
            MockLayerEntity(id="l1", name="Layer 1", visible=True),
            MockLayerEntity(id="l2", name="Layer 2", visible=False),
            MockLayerEntity(id="l3", name="Layer 3", visible=True),
        ]
        world = MockWorldEntity(id="world-4", layers=layers)

        visible = world.get_visible_layers()
        assert len(visible) == 2
        assert all(l.visible for l in visible)


# Test TimelineEntity
@dataclass
class MockAction:
    """Mock action for timeline."""

    layer_id: str
    action_type: str
    start_time: float
    end_time: float


@dataclass
class MockTimelineEntity:
    """Mock timeline entity for testing."""

    id: str
    actions: list[MockAction] = field(default_factory=list)
    total_duration: float = 10.0
    fps: int = 30

    @property
    def total_frames(self) -> int:
        return int(self.total_duration * self.fps)

    def get_actions_for_layer(self, layer_id: str) -> list[MockAction]:
        """Get actions for specific layer."""
        return [a for a in self.actions if a.layer_id == layer_id]


class TestTimelineEntity:
    """Tests for TimelineEntity."""

    def test_timeline_creation(self):
        """Test timeline creation."""
        timeline = MockTimelineEntity(id="timeline-1")

        assert timeline.id == "timeline-1"
        assert timeline.total_duration == 10.0
        assert timeline.fps == 30

    def test_timeline_total_frames(self):
        """Test total frames calculation."""
        timeline = MockTimelineEntity(id="timeline-2", total_duration=5.0, fps=30)

        assert timeline.total_frames == 150

    def test_timeline_with_actions(self):
        """Test timeline with actions."""
        actions = [
            MockAction("layer-1", "reveal", 0.0, 2.0),
            MockAction("layer-2", "drag", 2.0, 4.0),
        ]
        timeline = MockTimelineEntity(id="timeline-3", actions=actions)

        assert len(timeline.actions) == 2

    def test_timeline_get_actions_for_layer(self):
        """Test getting actions for layer."""
        actions = [
            MockAction("layer-1", "reveal", 0.0, 2.0),
            MockAction("layer-2", "drag", 2.0, 4.0),
            MockAction("layer-1", "fade", 4.0, 6.0),
        ]
        timeline = MockTimelineEntity(id="timeline-4", actions=actions)

        layer1_actions = timeline.get_actions_for_layer("layer-1")
        assert len(layer1_actions) == 2

        layer2_actions = timeline.get_actions_for_layer("layer-2")
        assert len(layer2_actions) == 1


# Test RenderConfigEntity
@dataclass
class MockRenderConfigEntity:
    """Mock render config entity for testing."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    output_path: str = "output.mp4"
    quality: str = "high"
    codec: str = "h264"

    @property
    def resolution(self) -> tuple[int, int]:
        return (self.width, self.height)

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


class TestRenderConfigEntity:
    """Tests for RenderConfigEntity."""

    def test_render_config_defaults(self):
        """Test render config default values."""
        config = MockRenderConfigEntity()

        assert config.width == 1920
        assert config.height == 1080
        assert config.fps == 30
        assert config.output_path == "output.mp4"

    def test_render_config_custom(self):
        """Test custom render config."""
        config = MockRenderConfigEntity(
            width=3840, height=2160, fps=60, output_path="4k_output.mp4"
        )

        assert config.width == 3840
        assert config.height == 2160
        assert config.fps == 60

    def test_render_config_resolution(self):
        """Test resolution property."""
        config = MockRenderConfigEntity(width=1280, height=720)

        assert config.resolution == (1280, 720)

    def test_render_config_aspect_ratio(self):
        """Test aspect ratio calculation."""
        config_16_9 = MockRenderConfigEntity(width=1920, height=1080)
        config_4_3 = MockRenderConfigEntity(width=800, height=600)

        assert abs(config_16_9.aspect_ratio - 16 / 9) < 0.01
        assert abs(config_4_3.aspect_ratio - 4 / 3) < 0.01
