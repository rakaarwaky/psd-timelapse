"""
Module: setup_timeline.py

Tujuan:
    Menyediakan factory function dan fixture untuk membangun `TimelineAggregate` dan `LayerEntity` mock yang dipakai oleh test timeline planning (s06).

Masalah:
    Setiap test file yang mereplikasi setup layer/timeline sendiri menyebabkan duplikasi dan inkonsistensi data test.

Solusi:
    Memusatkan builder fixture di sini sehingga semua tes s06 menggunakan data yang sama dan konsisten.
"""

from tests._00_foundation.domain_imports import Adapter_Pillow_Image, TimelineEntity
from tests._00_foundation.helper_test_output import get_output_dir

_image_processor = Adapter_Pillow_Image()


class _SimplePngDebugger:
    """Minimal replacement for the legacy PngDebugAdapter."""

    def __init__(self, output_dir: str):
        self._output_dir = output_dir

    def capture_frame(self, img, name: str = "debug"):
        from pathlib import Path

        path = Path(self._output_dir) / f"{name}.png"
        # Assuming img is a PIL object if using the Pillow implementation
        img.save(str(path))


def setup_timeline_env(test_case):
    """Initialize test output and debug port."""
    test_case.output_dir = get_output_dir(test_case)
    test_case.debug_port = _SimplePngDebugger(str(test_case.output_dir))


def visualize_timeline(
    debugger, timeline: TimelineEntity, filename: str = "timeline_chart"
):
    """
    Draws a Gantt-chart style visualization of the timeline.
    """
    width = 1000
    height = 50 + (len(timeline.actions) * 40)

    img = _image_processor.create_empty_image(
        width, height, color=(30, 30, 30), mode="RGB"
    )

    # Scale calculation
    duration = timeline.duration_seconds
    if duration == 0:
        duration = 1.0
    scale_x = (width - 100) / duration

    y = 50
    for i, action in enumerate(timeline.actions):
        x_start = 50 + (action.start_time * scale_x)
        x_end = 50 + ((action.start_time + action.duration) * scale_x)

        # Color based on action type
        color = (100, 200, 100, 255)  # Default green
        if "BRUSH" in str(action.reveal_style):
            color = (100, 150, 255, 255)  # Blue
        if "CAMERA" in str(action.reveal_style):
            color = (255, 100, 100, 255)  # Red
        if "IDLE" in str(action.reveal_style):
            color = (100, 100, 100, 255)  # Grey

        img = _image_processor.draw_rectangle(
            img,
            (int(x_start), y),
            (int(x_end), y + 30),
            color=color,
            outline=(255, 255, 255, 255),
            width=1,
        )

        # Label
        label = f"{action.layer_id} ({action.reveal_style.name if hasattr(action.reveal_style, 'name') else action.reveal_style})"
        img = _image_processor.draw_text(
            img, (int(x_start + 5), y + 8), label, color=(255, 255, 255, 255)
        )

        y += 40

    debugger.capture_frame(img, name=filename)
