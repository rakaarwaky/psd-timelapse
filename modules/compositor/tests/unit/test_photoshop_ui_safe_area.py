from modules.compositor.src.capabilities_photoshop_ui import photoshop_safe_area_geometry


def test_photoshop_safe_areas_share_runtime_boundaries() -> None:
    regions = photoshop_safe_area_geometry((1080, 1920))
    output = regions["output"]
    header = regions["header"]
    workspace = regions["workspace"]
    left_toolbar = regions["left_toolbar"]
    right_toolbar = regions["right_toolbar"]
    document = regions["document_viewport"]
    document_safe = regions["document_safe"]
    layers_panel = regions["layers_panel"]

    assert output == (0, 0, 1080, 1920)
    assert header[0] == output[0]
    assert header[2] == output[2]
    assert header[3] <= workspace[1]
    assert workspace[3] == layers_panel[1]
    assert left_toolbar[0] == workspace[0]
    assert left_toolbar[2] < document[0]
    assert right_toolbar[0] > document[2]
    assert document[1] >= workspace[1]
    assert document[3] == layers_panel[1]
    assert document_safe[0] > document[0]
    assert document_safe[1] > document[1]
    assert document_safe[2] < document[2]
    assert document_safe[3] < document[3]
