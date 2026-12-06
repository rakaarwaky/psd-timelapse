"""E2E test: Animator through the real CLI entrypoint and its real output."""

import contextlib
import io
import json
import unittest
from pathlib import Path

from modules.root_cli_main_entry import main

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def _run_cli(*argv: str) -> tuple[int, str]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = main(list(argv))
    return code, buffer.getvalue()


def _written_path(out: str, marker: str) -> Path:
    return Path(
        next(
            line[len(marker) :].strip()
            for line in out.splitlines()
            if line.startswith(marker)
        )
    )


class TestAnimatorCliEndToEnd(unittest.TestCase):
    """Real CLI lifecycle for the public Animator command."""

    def test_e2e_psd_input_runs_scripting_then_animator_chain(self):
        code, out = _run_cli("animator", str(FIXTURE))
        self.assertEqual(code, 0)
        written = _written_path(out, "Animator manifest written to: ")
        payload = json.loads(written.read_text(encoding="utf-8"))
        written.unlink(missing_ok=True)

        # every scripting layer carries forward (incl. static background)
        self.assertEqual(len(payload["layers"]), 5)
        animated = {
            layer_id: layer
            for layer_id, layer in payload["layers"].items()
            if layer["animation_type"] in {"brush", "drag"}
        }
        self.assertEqual(len(animated), 4)
        self.assertTrue(
            all(
                layer["motion_keyframes"]
                or layer["brush_keyframes"]
                or layer["drag_keyframes"]
                for layer in animated.values()
            )
        )

    def test_e2e_manifest_json_input_skips_scripting_stage(self):
        code, out = _run_cli("scripting", "run-pipeline", str(FIXTURE))
        self.assertEqual(code, 0)
        scripting_manifest = _written_path(out, "Manifest written to: ")

        try:
            code, out = _run_cli("animator", str(scripting_manifest))
            self.assertEqual(code, 0)
            written = _written_path(out, "Animator manifest written to: ")
            payload = json.loads(written.read_text(encoding="utf-8"))
            written.unlink(missing_ok=True)
        finally:
            scripting_manifest.unlink(missing_ok=True)

        self.assertIn("duration_seconds", payload)
        self.assertEqual(payload["fps"], 30.0)


if __name__ == "__main__":
    unittest.main()
