"""Smoke test: Scripting app boots and responds under five seconds."""

import time
import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


class TestScriptingSmoke(unittest.TestCase):
    """The only Scripting container must boot and answer quickly."""

    def test_smoke_container_boots_and_validates_fixture(self):
        started = time.perf_counter()
        container = ScriptingContainer()
        info = container.orchestrator.validate_psd(PsdFilePathVO(value=str(FIXTURE)))
        elapsed = time.perf_counter() - started

        self.assertEqual((info.width, info.height), (1500, 1500))
        self.assertLess(elapsed, 5.0, f"boot+validate took {elapsed:.2f}s")


if __name__ == "__main__":
    unittest.main()
