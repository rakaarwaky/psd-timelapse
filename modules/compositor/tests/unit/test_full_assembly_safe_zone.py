import json
from pathlib import Path

from modules.compositor.src.capabilities_photoshop_ui import photoshop_document_rect
from tools.render_full_assembly_no_camera import adaptive_safe_zone_transform, load_psd_layers


FIXTURE_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")


def test_adaptive_safe_zone_contains_design_mockup_silhouette() -> None:
    layer_images = load_psd_layers(FIXTURE_PSD)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["layers"]
    output_size = (1080, 1920)
    document_rect = photoshop_document_rect(output_size)

    transform = adaptive_safe_zone_transform(output_size, document_rect, layer_images, manifest)

    assert document_rect[0] < transform.safe_rect[0] < transform.safe_rect[2] < document_rect[2]
    assert document_rect[1] < transform.safe_rect[1] < transform.safe_rect[3] < document_rect[3]
    assert transform.pixels_per_scene > 0.0
    assert transform.source_bounds[2] > transform.source_bounds[0]
    assert transform.source_bounds[3] > transform.source_bounds[1]
