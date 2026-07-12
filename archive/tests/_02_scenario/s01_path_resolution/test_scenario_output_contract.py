from __future__ import annotations

"""
Module: test_scenario_output_contract.py

Tujuan:
    Menegakkan kontrak penggunaan `setup_output` agar sesuai dengan struktur folder scenario.

Masalah:
    Penggunaan `project_id` yang tidak sesuai dengan nama folder scenario dapat menyebabkan fragmentasi data dan metadata manifest yang tidak valid.

Solusi:
    Menggunakan analisis statis (AST) untuk memindai seluruh file test scenario dan memastikan setiap panggilan `setup_output` menggunakan literal yang valid sesuai konvensi folder.
"""

"""
Contract test for scenario output configuration.

Ensures `_02_scenario` tests do not configure ad-hoc output roots via setup_output.
"""

import ast
import unittest
from pathlib import Path

LEGACY_PROJECT_IDS = {"standardization_test", "manifest_test", "layers_test"}


def _extract_setup_output_project_ids(source: str) -> list[tuple[int, str]]:
    """
    Extract string literals passed to setup_output(...).

    Supports:
    - setup_output("scenario_name")
    - setup_output(project_id="scenario_name")
    """
    tree = ast.parse(source)
    results: list[tuple[int, str]] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func
        if not isinstance(func, ast.Attribute) or func.attr != "setup_output":
            continue

        if node.args:
            first_arg = node.args[0]
            if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                results.append((node.lineno, first_arg.value))

        for kw in node.keywords:
            if kw.arg != "project_id":
                continue
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                results.append((node.lineno, kw.value.value))

    return results


class TestScenarioOutputContract(unittest.TestCase):
    """Validates setup_output literals across scenario tests."""

    def test_setup_output_literals_match_scenario_folders(self) -> None:
        scenario_root = Path(__file__).resolve().parents[1]
        valid_scenarios = {p.name for p in scenario_root.iterdir() if p.is_dir()}
        test_files = sorted(scenario_root.rglob("test_*.py"))

        invalid_hits: list[str] = []
        legacy_hits: list[str] = []

        for test_file in test_files:
            source = test_file.read_text(encoding="utf-8")
            for line_no, project_id in _extract_setup_output_project_ids(source):
                location = f"{test_file}:{line_no}"
                if project_id in LEGACY_PROJECT_IDS:
                    legacy_hits.append(f"{location} -> {project_id}")
                elif project_id not in valid_scenarios:
                    invalid_hits.append(f"{location} -> {project_id}")

        self.assertFalse(
            legacy_hits,
            "Legacy scenario project_id found in setup_output:\n"
            + "\n".join(legacy_hits),
        )
        self.assertFalse(
            invalid_hits,
            "Invalid setup_output project_id (must match scenario folder name):\n"
            + "\n".join(invalid_hits),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
