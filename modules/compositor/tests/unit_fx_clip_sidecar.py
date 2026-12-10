"""FX clip sidecar: [FX] layers are masked to the static base layer's box.

The scene assembly writes one binary L-mode sidecar (255 inside the base
layer's content box, 0 outside) into the scene texture directory and tags
every ``[FX]n`` manifest layer with it, so the renderer's mask compositing
clips each FX layer's pixels to the document's visible bounds. The base
layer is the lowest-z static layer (``animation_type == "none"``); a PSD
without one gets no clip.
"""

from pathlib import Path

from PIL import Image

from modules.compositor.src.capabilities_compositor_scene_assembly import (
    CapabilitiesCompositorSceneAssembly,
)
from modules.compositor.src.utility_psd_loader import write_fx_clip_sidecar


def test_sidecar_is_binary_box_sized_to_union(tmp_path: Path) -> None:
    """255 inside the clip box, 0 outside, sized to the union of layer boxes."""
    layer_images = {
        "layer_base": ((10, 10, 50, 40), None),
        "layer_fx1": ((0, 0, 60, 50), None),
    }
    path = tmp_path / "fx-clip-layer_base.png"
    write_fx_clip_sidecar(path, (10, 10, 50, 40), layer_images)

    mask = Image.open(path).convert("L")
    # Union of (10,10,50,40) and (0,0,60,50) is (0,0,60,50).
    assert mask.size == (60, 50)
    # Inside the base box -> 255.
    assert mask.getpixel((15, 15)) == 255
    assert mask.getpixel((45, 35)) == 255
    # Outside the base box -> 0.
    assert mask.getpixel((0, 0)) == 0
    assert mask.getpixel((55, 45)) == 0


def test_sidecar_degrades_to_no_sidecar_on_missing_base(tmp_path: Path) -> None:
    """No static base layer in the manifest leaves every layer untagged."""
    manifest_layers = [
        {"id": "layer_fx1", "name": "[FX]1", "animation_type": "none"},
    ]
    layer_images = {"layer_fx1": ((0, 0, 10, 10), None)}
    # The base lookup requires the static layer to be present in layer_images.
    CapabilitiesCompositorSceneAssembly._write_fx_clip_sidecars(
        layer_images, manifest_layers, tmp_path
    )
    assert manifest_layers[0].get("mask_texture_path") is None


def test_fx_layers_get_the_sidecar_and_non_fx_do_not(tmp_path: Path) -> None:
    """Only [FX]n layers are tagged; a static element keeps no mask."""
    manifest_layers = [
        {"id": "layer_base", "name": "grunge copy 3", "animation_type": "none"},
        {"id": "layer_fx1", "name": "[FX]1", "animation_type": "none"},
        {"id": "layer_fx2", "name": "[FX]2", "animation_type": "none"},
        {"id": "layer_elem", "name": "hoodie", "animation_type": "brush"},
    ]
    layer_images = {
        "layer_base": ((10, 10, 50, 40), None),
        "layer_fx1": ((0, 0, 60, 50), None),
        "layer_fx2": ((0, 0, 60, 50), None),
        "layer_elem": ((0, 0, 60, 50), None),
    }
    CapabilitiesCompositorSceneAssembly._write_fx_clip_sidecars(
        layer_images, manifest_layers, tmp_path
    )
    by_id = {layer["id"]: layer for layer in manifest_layers}
    marker = "fx-clip-layer_base.png"
    assert by_id["layer_fx1"]["mask_texture_path"] == marker
    assert by_id["layer_fx2"]["mask_texture_path"] == marker
    assert "mask_texture_path" not in by_id["layer_elem"]
    assert by_id["layer_base"].get("mask_texture_path") is None
    assert (tmp_path / marker).is_file()


def test_psd_owned_mask_wins_over_the_clip(tmp_path: Path) -> None:
    """A PSD layer mask already present on an FX layer is not replaced."""
    manifest_layers = [
        {"id": "layer_base", "name": "bg", "animation_type": "none"},
        {"id": "layer_fx1", "name": "[FX]1", "mask_texture_path": "layer_fx1-mask.png"},
    ]
    layer_images = {
        "layer_base": ((0, 0, 40, 40), None),
        "layer_fx1": ((0, 0, 40, 40), None),
    }
    CapabilitiesCompositorSceneAssembly._write_fx_clip_sidecars(
        layer_images, manifest_layers, tmp_path
    )
    # The PSD marker survives; the clip does not overwrite it.
    assert manifest_layers[1]["mask_texture_path"] == "layer_fx1-mask.png"
    assert not (tmp_path / "fx-clip-layer_base.png").is_file()


def test_hidden_base_layer_gets_no_clip(tmp_path: Path) -> None:
    """A hidden static layer cannot act as the clip source; an FX layer
    never becomes the base even when it is the only static layer."""
    manifest_layers = [
        {"id": "layer_base", "name": "bg", "animation_type": "none", "visible": False},
        {"id": "layer_fx1", "name": "[FX]1", "animation_type": "none"},
    ]
    layer_images = {
        "layer_base": ((0, 0, 40, 40), None),
        "layer_fx1": ((0, 0, 40, 40), None),
    }
    CapabilitiesCompositorSceneAssembly._write_fx_clip_sidecars(
        layer_images, manifest_layers, tmp_path
    )
    assert manifest_layers[1].get("mask_texture_path") is None
