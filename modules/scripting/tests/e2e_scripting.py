"""E2E test: Scripting through the real CLI entrypoint and its real output."""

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


class TestScriptingCliEndToEnd(unittest.TestCase):
    """Real CLI lifecycle for every public Scripting subcommand."""

    def test_e2e_parse_prints_ordered_layer_names(self):
        code, out = _run_cli("scripting", "parse", str(FIXTURE))
        self.assertEqual(code, 0)
        for name in ("mockup only hoodie", "design left", "design center"):
            self.assertIn(name, out)

    def test_e2e_validate_reports_canvas_and_layers(self):
        code, out = _run_cli("scripting", "validate", str(FIXTURE))
        self.assertEqual(code, 0)
        self.assertIn("1500 x 1500 px", out)
        self.assertIn("4 top-level (4 total", out)

    def test_e2e_classify_prints_styles_and_reasons(self):
        code, out = _run_cli("scripting", "classify", str(FIXTURE))
        self.assertEqual(code, 0)
        self.assertIn("[BACKGROUND] none", out)
        self.assertIn("brush", out)
        self.assertIn("drag", out)

    def test_e2e_run_pipeline_writes_real_manifest(self):
        code, out = _run_cli("scripting", "run-pipeline", str(FIXTURE))
        self.assertEqual(code, 0)
        marker = "Manifest written to: "
        written_path = next(
            line[len(marker) :].strip()
            for line in out.splitlines()
            if line.startswith(marker)
        )
        payload = json.loads(Path(written_path).read_text(encoding="utf-8"))
        self.assertEqual(len(payload["layers"]), 4)
        Path(written_path).unlink(missing_ok=True)

    def test_e2e_unknown_subcommand_fails_with_usage(self):
        code, out = _run_cli("scripting", "transmogrify", str(FIXTURE))
        self.assertEqual(code, 2)
        self.assertIn("unknown-command: scripting transmogrify", out)


if __name__ == "__main__":
    unittest.main()
