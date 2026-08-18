"""Unit tests for animator manifest reader and writer infrastructure adapters."""

import json
import os
import tempfile
import unittest
import pytest

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.animator.taxonomy_animator_manifest_vo import (
    MotionKeyframeVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
)
from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe
from modules.animator.src.capabilities_animator_manifest_reader import (
    AdapterAnimatorManifestReader,
)
from modules.animator.src.capabilities_animator_manifest_writer import (
    AdapterAnimatorManifestWriter,
)


TEST_ASSERT = unittest.TestCase()


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def test_writer_saves_manifest_correctly(temp_dir):
    writer = AdapterAnimatorManifestWriter()

    # Create dummy AnimatorManifestVO
    motion_kf = MotionKeyframeVO(frame=0, x=100.0, y=200.0, opacity=1.0)
    brush_kf = BrushKeyframeVO(frame=10, pressure=0.8, size=15.0, opacity=0.9)
    drag_kf = DragKeyframeVO(frame=20, x=50.0, y=50.0)

    layer_manifest = AnimatorLayerManifestVO(
        layer_id="layer_1",
        motion_keyframes=[motion_kf],
        brush_keyframes=[brush_kf],
        drag_keyframes=[drag_kf],
    )

    camera_kf = CameraKeyframe(frame=0, center_x=960.0, center_y=540.0, zoom=1.0)

    manifest = AnimatorManifestVO(
        total_frames=100,
        fps=30.0,
        duration_seconds=3.33,
        layers={"layer_1": layer_manifest},
        camera_keyframes=[camera_kf],
    )

    out_file = os.path.join(temp_dir, "animator-manifest.json")
    saved_path = writer.save_manifest(manifest, FilePath(value=out_file))

    TEST_ASSERT.assertEqual(saved_path.value, out_file)
    TEST_ASSERT.assertTrue(os.path.exists(out_file))

    # Validate output JSON content
    with open(out_file, "r") as f:
        data = json.load(f)

    TEST_ASSERT.assertEqual(data["total_frames"], 100)
    TEST_ASSERT.assertEqual(data["fps"], 30.0)
    TEST_ASSERT.assertEqual(data["duration_seconds"], 3.33)
    TEST_ASSERT.assertIn("layer_1", data["layers"])
    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["layer_id"], "layer_1")
    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["motion_keyframes"][0]["frame"], 0)
    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["motion_keyframes"][0]["x"], 100.0)
    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["motion_keyframes"][0]["opacity"], 1.0)

    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["brush_keyframes"][0]["pressure"], 0.8)
    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["brush_keyframes"][0]["size"], 15.0)

    TEST_ASSERT.assertEqual(data["layers"]["layer_1"]["drag_keyframes"][0]["x"], 50.0)
    TEST_ASSERT.assertEqual(data["camera_keyframes"][0]["center_x"], 960.0)


def test_reader_finds_and_reads_manifest(temp_dir):
    reader = AdapterAnimatorManifestReader()

    # Create dummy scripting manifest
    scripting_data = {
        "total_frames": 300,
        "fps": 30.0,
        "duration_seconds": 10.0,
        "layers": [
            {
                "id": "layer_75",
                "name": "ewqeqwq",
                "sequence_folder": "layer_75/",
                "animation_type": "brush",
                "motion": "diagonal",
                "source_direction": "bottom-right",
                "visible_range": [0, 100],
                "duration": 3.33,
                "clip_duration": 1.0,
            }
        ],
    }

    # Save matching scripting manifest
    file_path = os.path.join(temp_dir, "scripting-manifest-20260713_120000.json")
    with open(file_path, "w") as f:
        json.dump(scripting_data, f)

    # Read manifest using specific path
    parsed = reader.read_manifest(FilePath(value=file_path))
    TEST_ASSERT.assertEqual(parsed.total_frames, 300)
    TEST_ASSERT.assertEqual(parsed.fps, 30.0)
    TEST_ASSERT.assertEqual(parsed.duration_seconds, 10.0)
    TEST_ASSERT.assertEqual(len(parsed.layers), 1)
    TEST_ASSERT.assertEqual(parsed.layers[0].id, "layer_75")
    TEST_ASSERT.assertEqual(parsed.layers[0].name, "ewqeqwq")
    TEST_ASSERT.assertEqual(parsed.layers[0].animation_type, "brush")
    TEST_ASSERT.assertEqual(parsed.layers[0].motion, "diagonal")
    TEST_ASSERT.assertEqual(parsed.layers[0].source_direction, "bottom-right")
    TEST_ASSERT.assertEqual(parsed.layers[0].visible_range, (0, 100))
    TEST_ASSERT.assertEqual(parsed.layers[0].duration, 3.33)
    TEST_ASSERT.assertEqual(parsed.layers[0].clip_duration, 1.0)

    # Test auto find manifest in directories
    found_path = reader.find_manifest(FilePath(value=temp_dir))
    TEST_ASSERT.assertEqual(found_path.value, file_path)


def test_reader_find_newest_manifest(temp_dir):
    reader = AdapterAnimatorManifestReader()

    # Create multiple scripting manifests with different timestamps
    scripting_data = {
        "total_frames": 100,
        "fps": 30.0,
        "duration_seconds": 3.33,
        "layers": [],
    }

    file_old = os.path.join(temp_dir, "scripting-manifest-20260713_010000.json")
    file_new = os.path.join(temp_dir, "scripting-manifest-20260713_020000.json")

    with open(file_old, "w") as f:
        json.dump(scripting_data, f)
    with open(file_new, "w") as f:
        json.dump(scripting_data, f)

    found_path = reader.find_manifest(FilePath(value=temp_dir))
    TEST_ASSERT.assertEqual(found_path.value, file_new)
