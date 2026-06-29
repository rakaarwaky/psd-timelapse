"""
Tujuan:
    Menyediakan verifikasi cepat untuk guardrail arsitektur test-path berbasis bootstrap.

Masalah:
    Verifier lama melakukan direct import src.core/src.infrastructure dari tests dan
    melanggar boundary governance.

Solusi:
    Verifier baru hanya menjalankan pemeriksaan berbasis filesystem + guardrail script
    tanpa direct import ke core/infrastructure.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GUARDRAIL_SCRIPT = PROJECT_ROOT / "scripts" / "verify_test_bootstrap_boundary.py"


def _run(command: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(command, capture_output=True, text=True, cwd=PROJECT_ROOT)
    return proc.returncode, proc.stdout, proc.stderr


def verify_guardrail() -> bool:
    """Verify bootstrap-boundary guardrail is executable and passes."""
    print("Verifying test bootstrap boundary guardrail...")

    if not GUARDRAIL_SCRIPT.exists():
        print(f"❌ Guardrail script not found: {GUARDRAIL_SCRIPT}")
        return False

    code, out, err = _run(
        [
            sys.executable,
            str(GUARDRAIL_SCRIPT),
            "--tests-root",
            "tests"
        ]
    )

    if out.strip():
        print(out.strip())
    if err.strip():
        print(err.strip())

    if code != 0:
        print("❌ Guardrail verification failed.")
        return False

    print("✅ Guardrail verification passed.")
    return True


def verify_required_paths() -> bool:
    """Verify key architecture paths exist."""
    print("\nVerifying key architecture paths...")
    required = [
        PROJECT_ROOT / "src" / "bootstrap" / "_03_testing" / "test_bootstrap.py",
        PROJECT_ROOT / "tests" / "_00_foundation" / "domain_imports.py",
        PROJECT_ROOT / "tests" / "_00_foundation" / "bootstrap_boundary_allowlist.txt",
    ]

    missing = [str(path) for path in required if not path.exists()]
    if missing:
        print(f"❌ Missing required path(s): {missing}")
        return False

    print("✅ Required architecture paths are present.")
    return True


def main() -> None:
    checks = [verify_required_paths(), verify_guardrail()]
    if all(checks):
        print("\n✨ Architecture verification completed successfully.")
        return

    print("\n💥 Architecture verification failed.")
    sys.exit(1)


if __name__ == "__main__":
    main()
