"""Unit tests for CapabilitiesScriptingManifestWriter behavior."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    ManifestContextVO,
    RevealStyleVO,
    TimelineAction,
)
from modules.shared.src.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO


class TestInfrastructureManifestWriter(unittest.TestCase):
    """Tests manifest naming, content, and overwrite behavior."""

    def setUp(self):
        self.writer = CapabilitiesScriptingManifestWriter()
        self.timeline = TimelineEntity(actions=[])
        self.context = ManifestContextVO()

    def test_generate_manifest_with_psd_path(self):
        """Should populate psd_path in ScriptingManifest."""
        psd_path = "/path/to/my_artwork.psd"
        manifest = self.writer.generate_manifest(
            self.timeline, context=self.context, psd_path=psd_path
        )
        self.assertEqual(manifest.psd_path, psd_path)

        # Check serialization contains psd_path at the top (first key)
        json_data = json.loads(manifest.to_json())
        self.assertEqual(json_data["psd_path"], psd_path)
        keys = list(json_data.keys())
        self.assertEqual(keys[0], "psd_path")

    def test_create_scripting_manifest_with_psd_path_filename(self):
        """Should save manifest using PSD filename and overwrite existing file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            psd_path = "/some/directory/cool_drawing.psd"
            manifest = self.writer.generate_manifest(
                self.timeline, context=self.context, psd_path=psd_path
            )

            # Save manifest using directory as output_path
            dest_dir = FilePath(value=tmpdir)
            saved_path = self.writer.create_scripting_manifest(
                manifest, output_path=dest_dir, psd_path=psd_path
            )

            expected_filename = "scripting-manifest-cool_drawing.json"
            self.assertEqual(os.path.basename(saved_path.value), expected_filename)
            self.assertTrue(os.path.exists(saved_path.value))

            # Verify contents
            with open(saved_path.value, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["psd_path"], psd_path)

            # Test overwrite
            new_manifest = ScriptingManifest(
                psd_path=psd_path,
                total_frames=999,
                fps=30.0,
                duration_seconds=0.0,
                layers=(),
            )
            saved_path_again = self.writer.create_scripting_manifest(
                new_manifest, output_path=dest_dir, psd_path=psd_path
            )

            self.assertEqual(saved_path_again.value, saved_path.value)
            with open(saved_path.value, "r", encoding="utf-8") as f:
                data_again = json.load(f)
            self.assertEqual(data_again["total_frames"], 999)


class TestManifestNameIsCanonical(unittest.TestCase):
    """The character cap is display-only; names stay canonical upstream (X-C4)."""

    def test_manifest_keeps_a_name_past_the_display_cap(self):
        """A 64-char PSD name reaches the manifest untouched."""
        long_name = "brush-stroke-outline-for-the-front-hoodie-print-panel-0123456789"
        timeline = TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l1",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                )
            ]
        )
        manifest = CapabilitiesScriptingManifestWriter().generate_manifest(
            timeline,
            context=ManifestContextVO(
                layer_bounds={"l1": Rect2D(x=0.0, y=0.0, width=100.0, height=80.0)},
                names={"l1": long_name},
            ),
        )
        self.assertEqual(manifest.layers[0].name, long_name)

    def test_layer_vo_display_name_is_not_truncated(self):
        """The VO trims whitespace only, leaving one owner for the cap."""
        long_name = "brush-stroke-outline-for-the-front-hoodie-print-panel-0123456789"
        layer = LayerVO(LayerId("l1"), f"  {long_name}  ")
        self.assertEqual(layer.display_name, long_name)


class TestManifestBlendsAndMasks(unittest.TestCase):
    """LayerManifest carries blend_mode + mask_texture_path from context mappings."""

    def setUp(self):
        self.writer = CapabilitiesScriptingManifestWriter()

    def _one_action_timeline(self) -> TimelineEntity:
        return TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l1",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                )
            ]
        )

    def test_manifest_defaults_when_mappings_absent(self):
        manifest = self.writer.generate_manifest(
            self._one_action_timeline(),
            context=ManifestContextVO(
                layer_bounds={"l1": Rect2D(x=0.0, y=0.0, width=10.0, height=10.0)}
            ),
        )
        self.assertEqual(manifest.layers[0].blend_mode, "normal")
        self.assertIsNone(manifest.layers[0].mask_texture_path)

    def test_manifest_carries_mappings_when_supplied(self):
        manifest = self.writer.generate_manifest(
            self._one_action_timeline(),
            context=ManifestContextVO(
                layer_bounds={"l1": Rect2D(x=0.0, y=0.0, width=10.0, height=10.0)},
                blend_modes={"l1": "multiply"},
                mask_paths={"l1": "l1-mask.png"},
            ),
        )
        self.assertEqual(manifest.layers[0].blend_mode, "multiply")
        self.assertEqual(manifest.layers[0].mask_texture_path, "l1-mask.png")
        # Round-trip through the JSON boundary: both fields must survive
        # to_json() / json.loads so the animator deserializer can read them.
        payload = json.loads(manifest.to_json())
        self.assertEqual(payload["layers"][0]["blend_mode"], "multiply")
        self.assertEqual(
            payload["layers"][0]["mask_texture_path"], "l1-mask.png"
        )

    def test_missing_mapping_key_uses_defaults(self):
        manifest = self.writer.generate_manifest(
            self._one_action_timeline(),
            context=ManifestContextVO(
                layer_bounds={"l1": Rect2D(x=0.0, y=0.0, width=10.0, height=10.0)},
                blend_modes={"l2": "screen"},
                mask_paths={"l2": "l2-mask.png"},
            ),
        )
        self.assertEqual(manifest.layers[0].blend_mode, "normal")
        self.assertIsNone(manifest.layers[0].mask_texture_path)
        # The absent-mapping layer still serializes its defaults.
        payload = json.loads(manifest.to_json())
        self.assertEqual(payload["layers"][0]["blend_mode"], "normal")
        self.assertIsNone(payload["layers"][0].get("mask_texture_path"))

    def test_multi_layer_blend_and_mask_are_orthogonal(self):
        # Two layers with different blend/mask values must each resolve
        # independently: a present value for one layer must not leak into
        # another, and the two mappings stay orthogonal per layer.
        timeline = TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l1",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                ),
                TimelineAction(
                    layer_id="l2",
                    start_time=2.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                ),
            ]
        )
        manifest = self.writer.generate_manifest(
            timeline,
            context=ManifestContextVO(
                layer_bounds={
                    "l1": Rect2D(x=0.0, y=0.0, width=10.0, height=10.0),
                    "l2": Rect2D(x=0.0, y=0.0, width=10.0, height=10.0),
                },
                blend_modes={"l1": "multiply"},
                mask_paths={"l2": "l2-mask.png"},
            ),
        )
        by_id = {layer.id: layer for layer in manifest.layers}
        self.assertEqual(by_id["l1"].blend_mode, "multiply")
        self.assertIsNone(by_id["l1"].mask_texture_path)
        self.assertEqual(by_id["l2"].blend_mode, "normal")
        self.assertEqual(by_id["l2"].mask_texture_path, "l2-mask.png")


class TestManifestWriteFailure(unittest.TestCase):
    """An unwritable output path raises through orchestrate with no partial manifest."""

    @classmethod
    def setUpClass(cls):
        if os.geteuid() == 0:
            raise unittest.SkipTest(
                "unwritable-path test requires a non-root user: root ignores chmod 0o555"
            )

    def test_unwritable_output_dir_raises_oserror_without_partial_file(self):
        fixture = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"
        tmpdir = tempfile.mkdtemp(prefix="psd-manifest-fail-")
        ro_dir = os.path.join(tmpdir, "ro")
        os.mkdir(ro_dir)
        output = os.path.join(ro_dir, "manifest.json")
        os.chmod(ro_dir, 0o555)
        try:
            orchestrator = ScriptingContainer().orchestrator
            with self.assertRaises(OSError):
                orchestrator.orchestrate(
                    PsdFilePathVO(value=str(fixture)),
                    output_path=ManifestPathVO(value=output),
                )
            self.assertFalse(os.path.exists(output))
        finally:
            os.chmod(ro_dir, 0o755)
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
