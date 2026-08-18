from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping


def test_native_scene_center_maps_to_document_center() -> None:
    mapping = CanvasMapping.from_scene_bounds(
        output_size=(1080, 1920),
        scene_size=(1254, 1298),
        scene_origin=(145, 80),
    )

    scene_center = (145 + 1254 / 2.0, 80 + 1298 / 2.0)
    output_center = mapping.scene_to_output(scene_center)
    document_center = (
        (mapping.document_rect.left + mapping.document_rect.right) / 2.0,
        (mapping.document_rect.top + mapping.document_rect.bottom) / 2.0,
    )
    world_center = mapping.scene_to_world(scene_center)

    assert output_center == document_center
    assert world_center.x == 0.0
    assert world_center.y == 0.0
    assert world_center.z == 0.0


def test_clip_bounds_are_in_world_coordinates_without_dead_transform() -> None:
    mapping = CanvasMapping.from_scene_bounds(
        output_size=(1080, 1920),
        scene_size=(1254, 1298),
        scene_origin=(145, 80),
    )

    left, bottom, right, top = mapping.clip_bounds_world()

    assert left < right
    assert bottom < top


def test_runtime_document_rect_is_preserved_as_mapping_source_of_truth() -> None:
    from modules.compositor.src.capabilities_canvas_mapping import CanvasRect

    runtime_rect = CanvasRect(left=108.0, top=259.0, right=972.0, bottom=1400.0)
    mapping = CanvasMapping.from_scene_bounds(
        output_size=(1080, 1920),
        scene_size=(1254, 1298),
        scene_origin=(145, 80),
        document_rect=runtime_rect,
    )

    assert mapping.document_rect == runtime_rect
    assert mapping.scene_to_output((145 + 1254 / 2.0, 80 + 1298 / 2.0)) == (540.0, 829.5)
