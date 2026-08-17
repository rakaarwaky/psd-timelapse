from pathlib import Path

from psd_tools import PSDImage

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.capabilities_scene_layers import PsdSceneLayerMapper


psd_path = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
psd = PSDImage.open(psd_path)
layer_images = {}
for layer in psd:
    image = layer.composite()
    if image is None or layer.bbox is None:
        continue
    layer_images[str(layer.name).split("\x00", 1)[0]] = (layer.bbox, image.convert("RGBA"))
scene_size, scene_origin = PsdSceneLayerMapper.infer_scene_space(layer_images)
mapping = CanvasMapping.from_scene_bounds((1080, 1920), scene_size, scene_origin)
manifest = [
    {"id": "mockup", "name": "mockup only hoodie", "animation_type": "none"},
    {"id": "left", "name": "design left", "animation_type": "brush"},
    {"id": "right", "name": "design right", "animation_type": "brush"},
    {"id": "center", "name": "design center", "animation_type": "drag"},
]
layers = PsdSceneLayerMapper.map_layers(layer_images, manifest, scene_size, Path("/tmp/scene-layer-diagnostic"), scene_origin)
print(f"scene_size={scene_size} scene_origin={scene_origin}")
print(f"document_rect={mapping.document_rect}")
print(f"scene_fit_scale={mapping.scene_fit_scale} ui_scale={mapping.ui_scale}")
print(f"clip_bounds_world={mapping.clip_bounds_world()}")
for name, (bounds, image) in layer_images.items():
    alpha_bbox = image.getchannel("A").getbbox()
    print(f"alpha={name} source_bounds={bounds} image_size={image.size} alpha_bbox={alpha_bbox}")
for layer in layers:
    position = layer.transform.position
    world = mapping.scene_to_world((position.x + scene_size[0] / 2.0 + scene_origin[0], scene_size[1] / 2.0 - position.y + scene_origin[1]))
    print(f"layer={layer.layer_id} kind={layer.kind} native_world=({world.x:.3f},{world.y:.3f},{world.z:.3f}) scene_position=({position.x:.3f},{position.y:.3f},{position.z:.3f})")
