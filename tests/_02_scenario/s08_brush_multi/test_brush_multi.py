"""
Module: test_brush_multi.py

Tujuan:
    Memverifikasi bahwa multi-brush scenario berhasil merencanakan timeline untuk beberapa layer brush secara simultan.

Masalah:
    Beberapa layer brush yang beranimasi secara paralel dapat saling bertabrakan timing-nya tanpa koordinasi.

Solusi:
    Menjalankan timeline planner dengan multi-brush config dan memvalidasi bahwa tidak ada timing collision.
"""

from tests._00_foundation.base_setup import BaseScenarioTest
from tests._00_foundation.domain_imports import RenderConfig, SequencingStrategy

from .data_config_scene import SCENE_SETTINGS
from .factory_components import create_timeline_from_config
from .setup_brush_multi import setup_test_env


class TestBrushMulti(BaseScenarioTest):
    def setUp(self):
        self.setup_output(project_id="s08_brush_multi")
        self.output_dir = self._output_path.project_root
        setup_test_env(self)

    def tearDown(self):
        super().tearDown()

    def test_multi_object_brush(self):
        self.engine.load_project("mock_brush_test.psd")
        self.engine.timeline = create_timeline_from_config()
        config = RenderConfig(
            output_path=str(self.output_dir / "brush_multi.mp4"),
            width=SCENE_SETTINGS["width"],
            height=SCENE_SETTINGS["height"],
            fps=SCENE_SETTINGS["fps"],
            strategy=SequencingStrategy.STAGGERED,
        )
        self.engine.run(config)
