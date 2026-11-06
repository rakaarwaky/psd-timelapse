"""Regression tests for PSD visibility -> LayerVO -> manifest mapping.

Root cause (t_d0ec965f / FR-SCRIPTING-001, FR-SCRIPTING-004):
- CapabilitiesPsdToolsAdapter._process_layers captured is_visible + opacity from psd-tools
  into PsdLayerDataVO, but load_psd_for_input() built LayerVO without them.
- LayerVO.is_visible was a derived property `opacity.value > 0` with a default
  Opacity(1.0), so every fully-opaque layer (including PSD-hidden ones) reported
  visible=True. That value flowed into layer_visibility in orchestrate() and then
  into LayerManifest.visible, so the manifest always said visible=true.

These tests pin the corrected behavior:
- A hidden PSD layer (visible=False) yields LayerVO.is_visible=False.
- The manifest emits visible:false for that layer.
- An opacity>0 layer that is *not* hidden stays visible:true.
- A PSD-hidden layer with opacity 255 still reports visible:false (the bug's
  exact signature: hidden-but-opaque).
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from psd_tools import PSDImage

from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import Opacity
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    PsdLayerDataVO,
)

_FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


class TestVisibilityMapping(unittest.TestCase):
    """Visibility must flow verbatim from the PSD eye-toggle, not opacity."""

    def test_hidden_layer_yields_is_visible_false(self):
        """UT-VIS-01: a PSD-hidden layer -> LayerVO.is_visible is False."""
        hidden_dto = PsdLayerDataVO(
            name="hidden",
            layer_id="layer_0",
            is_visible=False,
            left=0,
            top=0,
            width=10,
            height=10,
            opacity=255,
            blend_mode_key="norm",
        )
        vo = LayerVO(
            layer_id=LayerId(hidden_dto.layer_id),
            name=hidden_dto.name,
            is_visible=hidden_dto.is_visible,
            opacity=Opacity(hidden_dto.opacity / 255.0),
        )
        # The exact bug signature: hidden-but-opaque must NOT be visible.
        self.assertTrue(vo.opacity.value > 0)
        self.assertFalse(vo.is_visible)

    def test_visible_layer_yields_is_visible_true(self):
        """UT-VIS-02: a visible, opacity>0 layer stays visible:true."""
        dto = PsdLayerDataVO(
            name="shown",
            layer_id="layer_1",
            is_visible=True,
            left=0,
            top=0,
            width=10,
            height=10,
            opacity=255,
            blend_mode_key="norm",
        )
        vo = LayerVO(
            layer_id=LayerId(dto.layer_id),
            name=dto.name,
            is_visible=dto.is_visible,
            opacity=Opacity(dto.opacity / 255.0),
        )
        self.assertTrue(vo.is_visible)

    def test_is_visible_is_source_of_truth_not_opacity_derived(self):
        """UT-VIS-03: LayerVO.is_visible is a stored field, not a property."""
        vo = LayerVO(
            layer_id=LayerId("l0"),
            name="x",
            is_visible=False,
            opacity=Opacity(1.0),
        )
        self.assertFalse(vo.is_visible)
        # Sanity: the field is a dataclass field (mutable state, not property).
        self.assertIn("is_visible", LayerVO.__dataclass_fields__)


class TestVisibilityInManifest(unittest.TestCase):
    """End-to-end: a PSD-hidden layer surfaces as visible:false in the manifest."""

    @staticmethod
    def _make_psd_with_hidden_layer(tmp: Path) -> Path:
        """Clone the fixture and toggle one layer's PSD eye-toggle off."""
        mutated = tmp / "with-hidden.psd"
        shutil.copy2(_FIXTURE, mutated)
        psd = PSDImage.open(mutated)
        target = None
        for layer in psd.descendants():
            if layer.name == "design center":
                target = layer
                layer.visible = False
        if target is None:
            raise AssertionError("fixture layer 'design center' not found")
        saved = tmp / "with-hidden-saved.psd"
        psd.save(saved)
        return saved

    def test_hidden_psd_layer_reports_visible_false_in_manifest(self):
        """UT-VIS-10: orchestrate() emits visible:false for a PSD-hidden layer."""
        with tempfile.TemporaryDirectory() as directory:
            hidden_psd = self._make_psd_with_hidden_layer(Path(directory))
            container = ScriptingContainer()
            out = Path(directory) / "manifest.json"
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(hidden_psd)),
                output_path=ManifestPathVO(value=str(out)),
            )
            payload = json.loads(Path(path.value).read_text(encoding="utf-8"))

        by_name = {layer["name"]: layer for layer in payload["layers"]}
        self.assertIn("design center", by_name)
        self.assertFalse(
            by_name["design center"]["visible"],
            "PSD-hidden layer must be visible:false in the manifest",
        )
        # The other (visible) layers must remain visible:true.
        for name, layer in by_name.items():
            if name != "design center":
                self.assertTrue(
                    layer["visible"], f"visible layer {name} regressed to hidden"
                )

    def test_adapter_loads_hidden_layer_as_not_visible(self):
        """UT-VIS-11: load_psd_for_input exposes the PSD-hidden state directly."""
        with tempfile.TemporaryDirectory() as directory:
            hidden_psd = self._make_psd_with_hidden_layer(Path(directory))
            vos = CapabilitiesPsdToolsAdapter().load_psd_for_input(
                PsdFilePathVO(value=str(hidden_psd))
            )
        by_name = {vo.name: vo for vo in vos}
        self.assertIn("design center", by_name)
        hidden_vo = by_name["design center"]
        self.assertFalse(hidden_vo.is_visible)
        # hidden-but-fully-opaque: opacity is preserved even though hidden
        self.assertTrue(hidden_vo.opacity.value > 0)


if __name__ == "__main__":
    unittest.main()
