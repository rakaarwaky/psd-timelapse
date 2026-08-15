import unittest
from types import SimpleNamespace
from modules.scripting.src.capabilities_timeline_pipeline import TimelinePipeline
from modules.shared.src.scripting.taxonomy_scripting_vo import SequencingStrategy
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import Orientation, PathDirection
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO, FrameRatePresetVO, LayerCountVO
from modules.shared.src.common.taxonomy_common_vo import FrameRate, Duration


class TestTimelinePipelineHelpers(unittest.TestCase):
    def test_sort_layers_by_z_index(self):
        layer_1 = SimpleNamespace(z_index=SimpleNamespace(value=5))
        layer_2 = SimpleNamespace(z_index=SimpleNamespace(value=2))
        layer_3 = SimpleNamespace(z_index=SimpleNamespace(value=8))
        layers = [layer_1, layer_2, layer_3]

        sorted_layers = TimelinePipeline.sort_layers_by_z_index(layers)
        self.assertEqual([layer.z_index.value for layer in sorted_layers], [2, 5, 8])

    def test_estimate_duration(self):
        duration_parallel = TimelinePipeline.estimate_duration(5, SequencingStrategy.PARALLEL)
        self.assertGreater(duration_parallel, 0)

        duration_staggered = TimelinePipeline.estimate_duration(5, SequencingStrategy.STAGGERED)
        self.assertGreater(duration_staggered, duration_parallel)

    def test_get_duration_for_action(self):
        self.assertGreater(
            TimelinePipeline.get_duration_for_action(RevealStyleVO.DRAG).seconds, 0
        )
        self.assertGreater(
            TimelinePipeline.get_duration_for_action(RevealStyleVO.BRUSH).seconds, 0
        )
        self.assertGreater(
            TimelinePipeline.get_duration_for_action(RevealStyleVO.FADE).seconds, 0
        )

    def test_get_alternating_action_type(self):
        self.assertEqual(TimelinePipeline.get_alternating_action_type(0), RevealStyleVO.BRUSH)
        self.assertEqual(TimelinePipeline.get_alternating_action_type(1), RevealStyleVO.DRAG)

    def test_get_path_direction(self):
        dir_1 = TimelinePipeline.get_path_direction(Orientation.HORIZONTAL, RevealStyleVO.DRAG)
        self.assertEqual(dir_1, PathDirection.VERTICAL)

        dir_2 = TimelinePipeline.get_path_direction(Orientation.VERTICAL, RevealStyleVO.DRAG)
        self.assertEqual(dir_2, PathDirection.HORIZONTAL)

    def test_calculate_start_time(self):
        self.assertEqual(TimelinePipeline.calculate_start_time(SequencingStrategy.PARALLEL, 10.0, 2.0), 2.0)
        self.assertEqual(TimelinePipeline.calculate_start_time(SequencingStrategy.STAGGERED, 10.0, 2.0), 10.0)

    def test_resolve_frame_rate(self):
        fr = TimelinePipeline.resolve_frame_rate(FrameRate(fps=24.0))
        self.assertEqual(fr.fps, 24.0)

        fr_invalid = TimelinePipeline.resolve_frame_rate("invalid")
        self.assertEqual(fr_invalid.fps, 24.0)

    def test_resolve_preset(self):
        fr_film = TimelinePipeline.resolve_preset(FrameRatePresetVO("film"))
        self.assertEqual(fr_film.fps, 24.0)

        fr_ntsc = TimelinePipeline.resolve_preset(FrameRatePresetVO("ntsc"))
        self.assertEqual(fr_ntsc.fps, 30.0)

    def test_calculate_to_seconds(self):
        fr = FrameRate(fps=24.0)
        dur = TimelinePipeline.calculate_to_seconds(LayerCountVO(value=48), fr)
        self.assertEqual(dur.seconds, 2.0)

    def test_calculate_to_frames(self):
        fr = FrameRate(fps=24.0)
        count = TimelinePipeline.calculate_to_frames(Duration(seconds=2.0), fr)
        self.assertEqual(count.value, 48)


if __name__ == "__main__":
    unittest.main()
