"""
Module: verify_e2e_results.py

Tujuan:
    Memastikan hasil skenario E2E benar-benar output render nyata.

Masalah:
    Verifikasi lama hanya mengecek keberadaan file sehingga file dummy bisa lolos.

Solusi:
    Tambahkan validasi ffprobe, ukuran file, jumlah frame minimum, dan PNG sequence non-kosong.
"""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path


def _probe_video(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(video_path),
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        stderr = result.stderr.strip() or "Unknown ffprobe error"
        raise AssertionError(f"ffprobe failed for {video_path}: {stderr}")

    try:
        parsed = json.loads(result.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Invalid ffprobe JSON for {video_path}: {exc}") from exc

    return parsed


def _extract_video_metrics(probe: dict) -> tuple[int, int, float, int]:
    streams = probe.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise AssertionError("No video stream found in ffprobe output.")

    width = int(video_stream.get("width") or 0)
    height = int(video_stream.get("height") or 0)

    nb_frames_raw = video_stream.get("nb_frames")
    nb_frames = int(nb_frames_raw) if str(nb_frames_raw).isdigit() else 0

    duration_raw = video_stream.get("duration") or probe.get("format", {}).get(
        "duration"
    )
    duration = float(duration_raw) if duration_raw not in (None, "") else 0.0

    if nb_frames <= 0 and duration > 0:
        frame_rate = video_stream.get("r_frame_rate", "0/1")
        try:
            numerator, denominator = frame_rate.split("/", 1)
            fps = float(numerator) / max(float(denominator), 1.0)
            nb_frames = int(duration * fps)
        except Exception:
            nb_frames = 0

    return width, height, duration, nb_frames


def verify_execution_results(
    test_case: unittest.TestCase,
    director,
    output_video_path: str,
):
    """Verify validity of pipeline output with real artifact checks."""
    print("\n[5] Verifying Output Structure...")

    test_case.assertIsNotNone(director.world)
    test_case.assertIsNotNone(director.timeline)
    test_case.assertGreater(len(director.timeline.actions), 0)
    test_case.assertIsNotNone(director.media_path)

    manifest_path = director.media_path.manifest_path
    test_case.assertTrue(manifest_path.exists(), f"Manifest missing at {manifest_path}")
    print(f"    ✓ Manifest found: {manifest_path}")

    test_case.assertTrue(
        director.media_path.project_root.exists(), "Project root missing"
    )

    video_path = Path(output_video_path)
    test_case.assertTrue(video_path.exists(), f"Video file missing at {video_path}")
    test_case.assertEqual(video_path.suffix, ".mp4", "Output path is not an MP4")
    test_case.assertGreater(
        video_path.stat().st_size,
        0,
        "Video file exists but is empty (likely dummy artifact)",
    )

    probe = _probe_video(video_path)
    width, height, duration, nb_frames = _extract_video_metrics(probe)

    test_case.assertGreater(width, 0, "ffprobe width must be > 0")
    test_case.assertGreater(height, 0, "ffprobe height must be > 0")
    test_case.assertGreater(duration, 0.0, "ffprobe duration must be > 0")
    test_case.assertGreaterEqual(nb_frames, 1, "ffprobe frame count must be >= 1")

    print(
        f"    ✓ Video output valid: {video_path} "
        f"({width}x{height}, duration={duration:.2f}s, frames={nb_frames})"
    )

    png_folder = video_path.parent / f"{video_path.stem}_frames"
    test_case.assertTrue(
        png_folder.exists(), f"PNG Sequence folder missing at {png_folder}"
    )
    test_case.assertTrue(png_folder.is_dir(), "PNG path is not a directory")

    png_files = sorted(png_folder.glob("*.png"))
    test_case.assertGreater(
        len(png_files), 0, "No PNG frames generated in sequence folder"
    )
    test_case.assertGreater(
        png_files[0].stat().st_size,
        0,
        "First PNG frame is empty (likely dummy artifact)",
    )
    print(f"    ✓ PNG Sequence found: {len(png_files)} frames in {png_folder}")
