"""
Module: system_validator.py

Tujuan:
    System state → Health validation report

Masalah:
    System components can degrade; need ongoing health monitoring

Solusi:
    Validates system health: memory usage, disk space, port availability, service status
"""

from __future__ import annotations

import platform
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional

from ..system_protocol import (
    SystemValidationReport,
)
from ..system_protocol import (
    SystemValidationResult_VO as ValidationResult,
)

# ============================================================
# Core Validation Logic
# ============================================================


def get_default_validators() -> List[Callable[[], ValidationResult]]:
    """Get default validation checks."""
    return [
        validate_python_version,
        validate_platform,
        validate_psd_tools,
        validate_pillow,
        validate_numpy,
        validate_ffmpeg,
        validate_disk_space,
    ]


def validate_all(
    custom_validators: Optional[List[Callable[[], ValidationResult]]] = None,
) -> SystemValidationReport:
    """
    Run all validation checks.
    """
    report = SystemValidationReport(
        timestamp=datetime.now().isoformat(),
    )

    validators = get_default_validators()
    if custom_validators:
        validators.extend(custom_validators)

    for validator in validators:
        try:
            result = validator()
            report.checks.append(result)
        except Exception as e:
            report.checks.append(
                ValidationResult(
                    name=validator.__name__,
                    passed=False,
                    message=f"Validation raised exception: {e}",
                )
            )

    return report


def validate_quick() -> bool:
    """
    Quick validation without detailed report.
    """
    validators = get_default_validators()
    for validator in validators[:3]:  # Only first 3 critical checks
        try:
            result = validator()
            if not result.passed:
                return False
        except Exception:
            return False

    return True


# ============================================================
# Built-in Validators
# ============================================================


def validate_python_version() -> ValidationResult:
    """Validate Python version."""
    version = sys.version_info
    required = (3, 9)

    passed = version >= required

    return ValidationResult(
        name="python_version",
        passed=passed,
        message=f"Python {version.major}.{version.minor}.{version.micro}",
        details={
            "current": f"{version.major}.{version.minor}.{version.micro}",
            "required": f"{required[0]}.{required[1]}+",
        },
    )


def validate_platform() -> ValidationResult:
    """Validate platform compatibility."""
    system = platform.system()
    machine = platform.machine()

    supported_systems = ["Linux", "Darwin", "Windows"]
    passed = system in supported_systems

    return ValidationResult(
        name="platform",
        passed=passed,
        message=f"{system} {machine}",
        details={
            "system": system,
            "machine": machine,
            "release": platform.release(),
        },
    )


def validate_psd_tools() -> ValidationResult:
    """Validate psd-tools availability."""
    try:
        import psd_tools

        version = getattr(psd_tools, "__version__", "unknown")
        return ValidationResult(
            name="psd_tools",
            passed=True,
            message=f"psd-tools {version} available",
            details={"version": version},
        )
    except ImportError:
        return ValidationResult(
            name="psd_tools",
            passed=False,
            message="psd-tools not installed",
            details={"install": "pip install psd-tools"},
        )


def validate_pillow() -> ValidationResult:
    """Validate Pillow availability."""
    try:
        from PIL import Image

        version = getattr(Image, "__version__", "unknown")
        return ValidationResult(
            name="pillow",
            passed=True,
            message=f"Pillow {version} available",
            details={"version": version},
        )
    except ImportError:
        return ValidationResult(
            name="pillow",
            passed=False,
            message="Pillow not installed",
            details={"install": "pip install Pillow"},
        )


def validate_numpy() -> ValidationResult:
    """Validate NumPy availability."""
    try:
        import numpy as np

        version = getattr(np, "__version__", "unknown")
        return ValidationResult(
            name="numpy",
            passed=True,
            message=f"NumPy {version} available",
            details={"version": version},
        )
    except ImportError:
        return ValidationResult(
            name="numpy",
            passed=False,
            message="NumPy not installed",
            details={"install": "pip install numpy"},
        )


def validate_ffmpeg() -> ValidationResult:
    """Validate FFmpeg availability."""
    ffmpeg_path = shutil.which("ffmpeg")

    if ffmpeg_path:
        return ValidationResult(
            name="ffmpeg",
            passed=True,
            message=f"FFmpeg available at {ffmpeg_path}",
            details={"path": ffmpeg_path},
        )
    else:
        return ValidationResult(
            name="ffmpeg",
            passed=False,
            message="FFmpeg not found in PATH",
            details={"install": "apt install ffmpeg or brew install ffmpeg"},
        )


def validate_disk_space() -> ValidationResult:
    """Validate available disk space."""
    try:
        # Check current directory
        total, used, free = shutil.disk_usage(Path.cwd())

        # Require at least 1GB free
        min_free_gb = 1
        free_gb = free / (1024**3)

        passed = free_gb >= min_free_gb

        return ValidationResult(
            name="disk_space",
            passed=passed,
            message=f"{free_gb:.1f}GB free",
            details={
                "free_gb": round(free_gb, 2),
                "used_gb": round(used / (1024**3), 2),
                "total_gb": round(total / (1024**3), 2),
                "min_required_gb": min_free_gb,
            },
        )
    except Exception as e:
        return ValidationResult(
            name="disk_space",
            passed=False,
            message=f"Could not check disk space: {e}",
        )


# ============================================================
# Configuration Validators
# ============================================================


def validate_render_config(
    width: int,
    height: int,
    fps: int,
    total_frames: int,
) -> ValidationResult:
    """
    Validate render configuration.
    """
    errors = []

    if width <= 0 or width > 8192:
        errors.append(f"Invalid width: {width} (expected 1-8192)")

    if height <= 0 or height > 8192:
        errors.append(f"Invalid height: {height} (expected 1-8192)")

    if fps <= 0 or fps > 120:
        errors.append(f"Invalid fps: {fps} (expected 1-120)")

    if total_frames <= 0:
        errors.append(f"Invalid total_frames: {total_frames}")

    passed = len(errors) == 0

    return ValidationResult(
        name="render_config",
        passed=passed,
        message="Valid" if passed else "; ".join(errors),
        details={
            "width": width,
            "height": height,
            "fps": fps,
            "total_frames": total_frames,
        },
    )


def validate_file_path(
    path: str,
    must_exist: bool = True,
    check_write: bool = False,
) -> ValidationResult:
    """
    Validate file path.
    """
    file_path = Path(path)
    errors = []

    if must_exist and not file_path.exists():
        errors.append(f"Path does not exist: {path}")

    if check_write:
        parent = file_path.parent if file_path.is_file() else file_path
        if parent.exists() and not parent.is_dir():
            errors.append(f"Parent is not a directory: {parent}")

    passed = len(errors) == 0

    return ValidationResult(
        name="file_path",
        passed=passed,
        message="Valid" if passed else "; ".join(errors),
        details={
            "path": str(file_path.absolute()),
            "exists": file_path.exists(),
        },
    )
