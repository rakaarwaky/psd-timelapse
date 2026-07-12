from __future__ import annotations

"""
Module: test_setup_output_policy.py

Tujuan:
    Memvalidasi kebijakan runtime `project_id` pada kontrak `BaseScenarioTest.setup_output`.

Masalah:
    Dismatch antara identitas proyek dan lokasi folder scenario dapat menyebabkan fragmentasi output media dan inkonsistensi manifest.

Solusi:
    Menggunakan unit test untuk memverifikasi inferensi otomatis `project_id` dari modul dan memastikan penolakan (mismatch error) jika `project_id` tidak sesuai dengan domain scenario.
"""

"""Runtime policy tests for BaseScenarioTest.setup_output contract."""

import unittest

from tests._00_foundation.base_setup import MEDIA_OUTPUT_DIR, BaseScenarioTest


class _DummySmartDirectorScenarioTest(BaseScenarioTest):
    __module__ = "tests._02_scenario.s14_smart_director.test_policy_runtime"


class TestSetupOutputPolicy(unittest.TestCase):
    """Validates runtime behavior of scenario project_id policy."""

    def setUp(self) -> None:
        self.session_root = MEDIA_OUTPUT_DIR / "dev_session"
        self.session_root.mkdir(parents=True, exist_ok=True)

    def test_project_id_none_uses_inferred_scenario(self) -> None:
        case = _DummySmartDirectorScenarioTest()
        output_path = case.setup_output()
        try:
            self.assertEqual(
                output_path.project_root, self.session_root / "s14_smart_director"
            )
        finally:
            case.teardown_output()

    def test_project_id_matching_scenario_is_accepted(self) -> None:
        case = _DummySmartDirectorScenarioTest()
        output_path = case.setup_output(project_id="s14_smart_director")
        try:
            self.assertEqual(
                output_path.project_root, self.session_root / "s14_smart_director"
            )
        finally:
            case.teardown_output()

    def test_project_id_mismatch_raises_value_error(self) -> None:
        case = _DummySmartDirectorScenarioTest()
        legacy_project_id = "manifest_test"
        with self.assertRaises(ValueError):
            case.setup_output(project_id=legacy_project_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
