"""Unit tests for capabilities_output_pipeline."""

import pytest
import os
import tempfile

from modules.scripting.src.contract_scripting_protocol import (
    TimelineEntity,
    TimelineAction,
    RevealStyle,
    DesignNarrative,
    Duration,
)


@pytest.fixture
def simple_timeline():
    timeline = TimelineEntity(
        timeline_id="tl_test",
        duration=Duration(seconds=10.0),
    )
    timeline.actions = [
        TimelineAction(
            layer_id="layer_0",
            start_time=0.0,
            duration=3.0,
            reveal_style=RevealStyle.DRAG,
        ),
        TimelineAction(
            layer_id="layer_1",
            start_time=3.0,
            duration=4.0,
            reveal_style=RevealStyle.BRUSH,
        ),
    ]
    return timeline


@pytest.fixture
def narrative():
    return DesignNarrative(
        title="Test Narrative",
        chapter_count=1,
        total_duration_seconds=10.0,
    )


class TestGenerateManifest:
    def test_basic_manifest(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import generate_manifest

        manifest = generate_manifest(simple_timeline)
        assert manifest.total_frames > 0
        assert manifest.fps == 24
        assert manifest.layers is not None

    def test_custom_fps(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import generate_manifest

        manifest = generate_manifest(simple_timeline, fps=30)
        assert manifest.fps == 30

    def test_empty_timeline(self):
        from modules.scripting.src.capabilities_output_pipeline import generate_manifest

        timeline = TimelineEntity(timeline_id="tl_empty", duration=Duration(seconds=0))
        timeline.actions = []
        manifest = generate_manifest(timeline)
        assert manifest.total_frames == 0


class TestSaveManifest:
    def test_save_to_file(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import (
            generate_manifest,
            save_manifest,
        )

        manifest = generate_manifest(simple_timeline)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "manifest.json")
            result = save_manifest(manifest, path)
            assert os.path.exists(result)

    def test_save_to_directory(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import (
            generate_manifest,
            save_manifest,
        )

        manifest = generate_manifest(simple_timeline)
        with tempfile.TemporaryDirectory() as tmpdir:
            result = save_manifest(manifest, tmpdir)
            assert os.path.exists(result)
            assert result.endswith("manifest.json")


class TestGeneratePythonScript:
    def test_basic_script(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import generate_python_script

        script = generate_python_script(simple_timeline)
        assert "def load_script()" in script
        assert "TimelineEntity" in script

    def test_script_with_actions(self, simple_timeline):
        from modules.scripting.src.capabilities_output_pipeline import generate_python_script

        script = generate_python_script(simple_timeline)
        assert "Action(" in script
        assert "layer_0" in script


class TestBuildProjectManifest:
    def test_build_manifest(self, narrative):
        from modules.scripting.src.capabilities_output_pipeline import build_project_manifest
        from modules.scripting.src.contract_scripting_protocol import LayerEntity
        from modules.shared.src.common.taxonomy_common_vo import LayerId

        layers = [LayerEntity(id=LayerId(f"l{i}"), name=f"L{i}") for i in range(3)]
        manifest = build_project_manifest(narrative, layers)
        assert manifest.project_id is not None
        assert len(manifest.layers) == 3


class TestMiscHelpers:
    def test_module_version(self):
        from modules.scripting.src.capabilities_output_pipeline import get_module_version

        version = get_module_version()
        assert "AES" in version

    def test_describe_pre_production(self):
        from modules.scripting.src.capabilities_output_pipeline import describe_pre_production

        desc = describe_pre_production()
        assert len(desc) > 0
