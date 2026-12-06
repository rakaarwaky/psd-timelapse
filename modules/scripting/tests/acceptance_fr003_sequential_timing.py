"""Acceptance test for FR-SCRIPTING-003: Calculate sequential timing.

FRD reference: modules/scripting/FRD.md — FR-SCRIPTING-003.
Business requirement: approved P0 durations (DRAG 3.0s, BRUSH 2.5s,
NONE 0.0s), each animated reveal followed by a clip-mask hold and — when
another animated layer follows — a shot-transition hold of
HOLD_AFTER_REVEAL_SECONDS; a still INTRO_DURATION opening beat and a
still OUTRO_DURATION closing beat; strictly sequential processing.
"""

import itertools
import json
import tempfile
import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    CLIP_MASK_DURATION_SECONDS,
    DRAG_DURATION,
    HOLD_AFTER_REVEAL_SECONDS,
    INTRO_DURATION,
    INTRO_ZOOM_DURATION,
    OUTRO_DURATION,
)

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"
SINGLE_LAYER_FIXTURE = (
    Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"
)


class TestAcceptanceFR003SequentialTiming(unittest.TestCase):
    """FR-003 acceptance: the produced timing honors P0 business rules."""

    def setUp(self):
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(FIXTURE)),
                output_path=ManifestPathVO(value=str(Path(directory) / "m.json")),
            )
            self.payload = json.loads(Path(path.value).read_text(encoding="utf-8"))

    def test_fr003_p0_durations_and_clip_hold_per_layer(self):
        # Animated layers honor P0 durations + clip hold; the static
        # background spans the full window (no reveal, no hold).
        # Timeline: intro (0.2+1.0) + 3 animated layers with hold + 1 final animated layer (no hold) + outro
        intro = INTRO_DURATION + INTRO_ZOOM_DURATION
        layer1 = BRUSH_DURATION + CLIP_MASK_DURATION_SECONDS + HOLD_AFTER_REVEAL_SECONDS  # design left
        layer2 = BRUSH_DURATION + CLIP_MASK_DURATION_SECONDS + HOLD_AFTER_REVEAL_SECONDS  # design right
        layer3 = DRAG_DURATION + CLIP_MASK_DURATION_SECONDS + HOLD_AFTER_REVEAL_SECONDS  # design center
        layer4 = BRUSH_DURATION + CLIP_MASK_DURATION_SECONDS  # rhinestone (final, no hold)
        total = intro + layer1 + layer2 + layer3 + layer4 + OUTRO_DURATION
        expected = {
            "mockup only hoodie": (round(total, 3), 0.0),
            "design left": (2.5, 0.5),
            "design right": (2.5, 0.5),
            "design center": (3.0, 0.5),
            "rhinestone": (2.5, 0.5),
        }
        actual = {
            layer["name"]: (layer["duration"], layer["clip_duration"])
            for layer in self.payload["layers"]
        }
        self.assertEqual(actual, expected)

    def test_fr003_timeline_advances_sequentially_in_frames(self):
        fps = self.payload["fps"]
        ranges = [tuple(layer["visible_range"]) for layer in self.payload["layers"]]
        self.assertEqual(ranges[0], (0, self.payload["total_frames"]))
        animated = ranges[1:]
        # The intro is a still beat plus the camera's zoom-in glide into the
        # first shot, so the first reveal starts after both.
        intro_total = INTRO_DURATION + INTRO_ZOOM_DURATION
        self.assertEqual(animated[0][0], round(intro_total * fps))
        # Between two animated shots the timeline carries the
        # shot-transition hold on top of the previous window's end.
        hold_frames = round(HOLD_AFTER_REVEAL_SECONDS * fps)
        for (_, prev_end), (start, _) in itertools.pairwise(animated):
            self.assertEqual(start, prev_end + hold_frames)
        # visible_range spans reveal + clip hold: brush 3.0s, drag 3.5s
        # (0.2s still + 1.0s zoom-in intro | brush | hold | brush | hold |
        #  drag | 2.0s outro)
        second_start = intro_total + 3.0 + HOLD_AFTER_REVEAL_SECONDS
        self.assertEqual(
            animated[1],
            (round(second_start * fps), round((second_start + 3.0) * fps)),
        )
        third_start = second_start + 3.0 + HOLD_AFTER_REVEAL_SECONDS
        self.assertEqual(
            animated[2],
            (round(third_start * fps), round((third_start + 3.5) * fps)),
        )

    def test_fr003_total_frames_cover_full_timeline(self):
        fps = self.payload["fps"]
        last_end = self.payload["layers"][-1]["visible_range"][1]
        # The timeline closes with the still outro hold after the final
        # reveal's window (which itself carries the clip-mask hold).
        self.assertEqual(
            self.payload["total_frames"], last_end + round(OUTRO_DURATION * fps)
        )
        self.assertEqual(self.payload["duration_seconds"], 18.7)
        self.assertEqual(self.payload["total_frames"], 561)


class TestAcceptanceFR003BackgroundOnlyTimeline(unittest.TestCase):
    """FR-003 edge case: a reveal-free timeline still yields the intro hold."""

    def setUp(self):
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(SINGLE_LAYER_FIXTURE)),
                output_path=ManifestPathVO(value=str(Path(directory) / "m.json")),
            )
            self.payload = json.loads(Path(path.value).read_text(encoding="utf-8"))

    def test_fr003_background_only_timeline_holds_the_intro_duration(self):
        self.assertEqual(self.payload["duration_seconds"], INTRO_DURATION)
        self.assertGreater(self.payload["total_frames"], 0)
        self.assertEqual(
            self.payload["total_frames"],
            int(INTRO_DURATION * self.payload["fps"]),
        )

    def test_fr003_background_layer_carries_no_reveal_and_no_clip_hold(self):
        (only,) = self.payload["layers"]
        self.assertEqual(only["animation_type"], "none")
        # A static layer's duration is the window it stays visible, so the lone
        # background spans the hold; there is no reveal and no clip mask.
        self.assertEqual(only["duration"], INTRO_DURATION)
        self.assertEqual(only["clip_duration"], 0.0)
        self.assertEqual(only["visible_range"], [0, self.payload["total_frames"]])


if __name__ == "__main__":
    unittest.main()
