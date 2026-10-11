from modules.shared.src.compositor.utility_photoshop_geometry import (
    photoshop_safe_area_geometry,
)


def test_safe_area_geometry_has_no_inverted_rectangles_at_extreme_sizes() -> None:
    """X-C3: the Layers band is sized from the canvas width, so landscape and
    short layouts used to lift its top above the document viewport and emit
    inverted rects (bottom < top). Every region must stay ordered and inside
    the output at sizes the reference layout was never tuned for.
    """
    for output_size in ((320, 480), (1920, 1080), (4000, 600), (600, 4000)):
        width, height = output_size
        regions = photoshop_safe_area_geometry(output_size)
        for name, (left, top, right, bottom) in regions.items():
            assert left <= right, f"{name} x-inverted at {output_size}"
            assert top <= bottom, f"{name} y-inverted at {output_size}"
            assert 0 <= left and right <= width, (
                f"{name} x outside frame at {output_size}"
            )
            assert 0 <= top and bottom <= height, (
                f"{name} y outside frame at {output_size}"
            )
        document = regions["document_viewport"]
        layers_panel = regions["layers_panel"]
        workspace = regions["workspace"]
        # The shared boundary that was inverting must stay intact...
        assert document[3] == layers_panel[1] == workspace[3]
        # ...and the document viewport must keep real, positive height.
        assert document[3] > document[1]
        assert document[2] > document[0]


def test_certified_portrait_layers_boundary_is_unchanged() -> None:
    """The height cap must not move the shipped portrait layout: at 1080x1920
    the Layers band top is pinned to the document viewport bottom it renders to.
    """
    regions = photoshop_safe_area_geometry((1080, 1920))
    assert regions["layers_panel"][1] == 1358
    assert regions["document_viewport"] == (109, 259, 971, 1358)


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
