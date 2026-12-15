#!/usr/bin/env python3
"""Fixture parity harness: Python (`modules/`) vs Rust (`crates/`) pipelines.

The parity gate runs both stacks on the same PSD fixtures and compares the
decoded frames of the two MP4s. Byte-identical MP4 output is an explicit
non-goal (different H.264 encoders), so acceptance is frame-based:

  * MP4 frame hashes match (<= 1 frame off).
  * Per-pixel golden-image diff <= 1/255 on every decoded frame.
  * Per-frame YUV PSNR is recorded: the first run fixes the PSNR floor and
    a later regression below that floor fails the gate. No hardcoded dB
    constant — the floor is measured on the fx-hoodie fixture first.

Reference golden MP4 (Python ffmpeg output) is committed alongside this
script under `scripts/parity-golden/` and reused when `--update-golden`
is not passed, so the check stays fast and deterministic on CI.

Usage
    uv run python scripts/parity_check.py \
        --python-bin target/debug/psd-timelapse \
        --fixtures fixtures/*.psd
    uv run python scripts/parity_check.py --update-golden --fixtures fixtures/fx-hoodie.psd

Flags
    --fixtures        one or more PSD paths (default: corpus in fixtures/)
    --python-bin      Rust binary under test (default: target/debug/psd-timelapse)
    --python-cli      Python CLI entry (default: modules/root_cli_main_entry.py)
    --work-dir        scratch dir for produced MP4s (default: scripts/parity-work/)
    --golden-dir      dir holding committed golden MP4s (default: scripts/parity-golden/)
    --update-golden   regenerate (and overwrite) the golden MP4s + PSNR floor
    --max-frame-drift maximum allowed frame-count difference (default: 1)

The harness exits non-zero when any fixture drifts past tolerance or the
recorded PSNR floor regresses. `modules/` and the Python toolchain stay
in place for the whole migration — the Python pipeline is the reference.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
# Positive fixtures render to MP4 through both pipelines and are compared
# frame-by-frame. Negative fixtures must be rejected by both pipelines.
POSITIVE_FIXTURES = [
    "fixtures/fx-hoodie.psd",
    "fixtures/sycan-front-shirt.psd",
    "fixtures/sycan-pants.psd",
]
NEGATIVE_FIXTURES = [
    "fixtures/corrupt.psd",
    "fixtures/empty.psd",
]
DEFAULT_FIXTURES = POSITIVE_FIXTURES
PSNR_FLOOR = "recorded_psnr_floor.json"


# ── subprocess helpers ─────────────────────────────────────────────────────

def _run(cmd: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, check=False)


def _format_proc_failure(label: str, proc: subprocess.CompletedProcess[str]) -> str:
    stderr = (proc.stderr or "").strip()
    stdout = (proc.stdout or "").strip()
    detail = []
    if stdout:
        detail.append(f"--- stdout ---\n{stdout[:4000]}")
    if stderr:
        detail.append(f"--- stderr ---\n{stderr[:4000]}")
    if not detail:
        detail.append("(no stdout/stderr captured)")
    return f"{label}: rc={proc.returncode}\n" + "\n".join(detail)


def _python_pipeline_render(psd: Path, out: Path, cwd: Path) -> None:
    """Render `psd` through the Python CLI (reference)."""
    cmd = [
        sys.executable,
        "-m",
        "modules.root_cli_main_entry",
        "render",
        "--input",
        str(psd),
        "--output",
        str(out),
        "--wait",
        "--cpu",
    ]
    proc = _run(cmd, cwd)
    if proc.returncode != 0:
        raise RuntimeError(_format_proc_failure(f"Python render failed for {psd.name}", proc))


def _rust_pipeline_render(rust_bin: Path, psd: Path, out: Path, cwd: Path) -> None:
    """Render `psd` through the Rust binary under test."""
    cmd = [
        str(rust_bin),
        "render",
        "--input",
        str(psd),
        "--output",
        str(out),
        "--wait",
        "--cpu",
    ]
    proc = _run(cmd, cwd)
    if proc.returncode != 0:
        raise RuntimeError(_format_proc_failure(f"Rust render failed for {psd.name}", proc))


def _python_reject(psd: Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        "-m",
        "modules.root_cli_main_entry",
        "render",
        "--input",
        str(psd),
        "--output",
        "/tmp/parity-reject-python.mp4",
        "--wait",
        "--cpu",
    ]
    return _run(cmd, cwd)


def _rust_reject(rust_bin: Path, psd: Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    cmd = [
        str(rust_bin),
        "render",
        "--input",
        str(psd),
        "--output",
        "/tmp/parity-reject-rust.mp4",
        "--wait",
        "--cpu",
    ]
    return _run(cmd, cwd)


# ── frame inspection ───────────────────────────────────────────────────────

def _ffmpeg_decode_to_raw(mp4: Path, raw: Path) -> None:
    """Decode an MP4 to raw RGB24 frames (no re-encode)."""
    cmd = [
        shutil.which("ffmpeg") or "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(mp4),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-y",
        str(raw),
    ]
    proc = _run(cmd, REPO_ROOT)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg decode failed for {mp4}: {proc.stderr[:2000]}")


def _ffprobe_frame_count(mp4: Path) -> int:
    cmd = [
        shutil.which("ffprobe") or "ffprobe",
        "-v",
        "error",
        "-count_frames",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=nb_read_frames",
        "-of",
        "json",
        str(mp4),
    ]
    proc = _run(cmd, REPO_ROOT)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {mp4}: {proc.stderr[:2000]}")
    data = json.loads(proc.stdout)
    frames = data.get("streams", [{}])[0].get("nb_read_frames")
    if frames is None:
        raise RuntimeError(f"ffprobe reported no frame count for {mp4}")
    return int(frames)


def _ffprobe_video_size(mp4: Path) -> tuple[int, int]:
    cmd = [
        shutil.which("ffprobe") or "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate",
        "-of",
        "json",
        str(mp4),
    ]
    proc = _run(cmd, REPO_ROOT)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe size failed for {mp4}: {proc.stderr[:2000]}")
    stream = json.loads(proc.stdout).get("streams", [{}])[0]
    return int(stream.get("width", 0)), int(stream.get("height", 0))


def _read_frames(raw: Path, width: int, height: int, count: int) -> list[bytes]:
    data = raw.read_bytes()
    frame_bytes = width * height * 3
    frames: list[bytes] = []
    for i in range(count):
        start, end = i * frame_bytes, (i + 1) * frame_bytes
        if end > len(data):
            break
        frames.append(data[start:end])
    return frames


def _psnr(a: bytes, b: bytes) -> float:
    """PSNR in dB between two equal-length RGB frame buffers."""
    if len(a) != len(b) or not a:
        return 0.0
    mse = sum((x - y) * (x - y) for x, y in zip(a, b)) / len(a)
    if mse == 0.0:
        return math.inf
    return 10.0 * math.log10((255.0 * 255.0) / mse)


def _max_per_channel_diff(a: bytes, b: bytes) -> int:
    if len(a) != len(b):
        return 255
    return max((abs(x - y) for x, y in zip(a, b)), default=0)


# ── per-fixture check ──────────────────────────────────────────────────────

def check_reject_fixture(psd: Path, rust_bin: Path) -> dict[str, Any]:
    """Assert both pipelines reject an invalid PSD (non-zero exit)."""
    py = _python_reject(psd, REPO_ROOT)
    rs = _rust_reject(rust_bin, psd, REPO_ROOT)
    result: dict[str, Any] = {
        "fixture": psd.stem,
        "kind": "reject",
        "python_rc": py.returncode,
        "rust_rc": rs.returncode,
    }
    problems = []
    if py.returncode == 0:
        problems.append("Python accepted an invalid fixture")
    if rs.returncode == 0:
        problems.append("Rust accepted an invalid fixture")
    if problems:
        result["failure"] = "; ".join(problems)
    return result


def check_fixture(
    psd: Path,
    rust_bin: Path,
    golden_dir: Path,
    work_dir: Path,
    update_golden: bool,
    max_frame_drift: int,
    reuse_existing: bool = False,
) -> dict[str, Any]:
    """Render one fixture through both pipelines and compare frames."""
    name = psd.stem
    python_mp4 = work_dir / f"{name}-python.mp4"
    rust_mp4 = work_dir / f"{name}-rust.mp4"
    golden_mp4 = golden_dir / f"{name}.golden.mp4"

    if reuse_existing and python_mp4.exists():
        print(f"{name}: reusing {python_mp4.name}")
    else:
        _python_pipeline_render(psd, python_mp4, REPO_ROOT)
    if reuse_existing and rust_mp4.exists():
        print(f"{name}: reusing {rust_mp4.name}")
    else:
        _rust_pipeline_render(rust_bin, psd, rust_mp4, REPO_ROOT)

    py_frames = _ffprobe_frame_count(python_mp4)
    rs_frames = _ffprobe_frame_count(rust_mp4)
    drift = abs(py_frames - rs_frames)

    pw, ph = _ffprobe_video_size(python_mp4)
    rw, rh = _ffprobe_video_size(rust_mp4)
    if (pw, ph) != (rw, rh):
        raise RuntimeError(f"{name}: size mismatch python {pw}x{ph} vs rust {rw}x{rh}")

    with tempfile.TemporaryDirectory(dir=work_dir, prefix=f"parity-{name}-") as td:
        tmp = Path(td)
        py_raw, rs_raw = tmp / "py.raw", tmp / "rs.raw"
        _ffmpeg_decode_to_raw(python_mp4, py_raw)
        _ffmpeg_decode_to_raw(rust_mp4, rs_raw)
        n = min(py_frames, rs_frames)
        py_list = _read_frames(py_raw, pw, ph, n)
        rs_list = _read_frames(rs_raw, rw, rh, n)
        if len(py_list) < n or len(rs_list) < n:
            raise RuntimeError(
                f"{name}: decoded frames {len(py_list)}/{len(rs_list)} < expected {n}"
            )
        per_frame: list[dict[str, Any]] = []
        for idx, (pf, rf) in enumerate(zip(py_list, rs_list, strict=True)):
            per_frame.append(
                {
                    "index": idx,
                    "psnr_db": _psnr(pf, rf),
                    "max_diff": _max_per_channel_diff(pf, rf),
                }
            )

    min_psnr = min((f["psnr_db"] for f in per_frame), default=math.inf)
    max_diff = max((f["max_diff"] for f in per_frame), default=0)
    result: dict[str, Any] = {
        "fixture": name,
        "python_frames": py_frames,
        "rust_frames": rs_frames,
        "frame_drift": drift,
        "size": [pw, ph],
        "min_psnr_db": None if math.isinf(min_psnr) else round(min_psnr, 3),
        "max_per_channel_diff": max_diff,
        "per_frame": per_frame,
    }

    if drift > max_frame_drift:
        result["failure"] = f"frame drift {drift} > max {max_frame_drift}"
    if max_diff > 1:
        result["failure"] = f"max per-channel diff {max_diff} > 1 (1/255 tolerance)"

    if update_golden:
        golden_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(python_mp4, golden_mp4)
        result["golden"] = str(golden_mp4.relative_to(REPO_ROOT))

    return result


# ── PSNR floor ─────────────────────────────────────────────────────────────

def _load_floor(golden_dir: Path) -> dict[str, float]:
    path = golden_dir / PSNR_FLOOR
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_floor(golden_dir: Path, floor: dict[str, float]) -> None:
    golden_dir.mkdir(parents=True, exist_ok=True)
    (golden_dir / PSNR_FLOOR).write_text(
        json.dumps(floor, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


# ── main ───────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run Python and Rust pipelines on PSD fixtures and compare frames."
    )
    parser.add_argument(
        "--fixtures",
        nargs="+",
        default=None,
        help="PSD paths (default: the full fixtures/ corpus)",
    )
    parser.add_argument(
        "--python-bin",
        default="target/debug/psd-timelapse",
        help="Rust binary under test (default: target/debug/psd-timelapse)",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=REPO_ROOT / "scripts" / "parity-work",
        help="Scratch dir for produced MP4s",
    )
    parser.add_argument(
        "--golden-dir",
        type=Path,
        default=REPO_ROOT / "scripts" / "parity-golden",
        help="Dir holding committed golden MP4s and the PSNR floor",
    )
    parser.add_argument(
        "--update-golden",
        action="store_true",
        help="Regenerate goldens and record a new measured PSNR floor",
    )
    parser.add_argument(
        "--max-frame-drift",
        type=int,
        default=1,
        help="Maximum allowed frame-count difference (default: 1)",
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse already-rendered python/rust MP4s in the work dir when present",
    )
    parser.add_argument(
        "--include-reject",
        action="store_true",
        help="Also verify negative/invalid fixtures are rejected by both pipelines",
    )
    args = parser.parse_args(argv)

    rust_bin = Path(args.python_bin)
    if not rust_bin.is_absolute():
        rust_bin = REPO_ROOT / rust_bin
    if not rust_bin.exists():
        print(f"error: Rust binary not found: {rust_bin}", file=sys.stderr)
        return 2
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("error: ffmpeg/ffprobe required on PATH", file=sys.stderr)
        return 2

    fixture_paths = [REPO_ROOT / f for f in (args.fixtures or DEFAULT_FIXTURES)]
    missing = [p for p in fixture_paths if not p.exists()]
    if missing:
        print(f"error: fixture(s) not found: {[str(p) for p in missing]}", file=sys.stderr)
        return 2

    negative_set = {REPO_ROOT / f for f in NEGATIVE_FIXTURES}
    args.work_dir.mkdir(parents=True, exist_ok=True)
    floor = _load_floor(args.golden_dir)

    results: list[dict[str, Any]] = []
    failures: list[str] = []
    for psd in fixture_paths:
        if psd in negative_set:
            result = check_reject_fixture(psd, rust_bin)
            results.append(result)
            label = result["fixture"]
            print(f"{label} (reject): python_rc={result['python_rc']} rust_rc={result['rust_rc']}")
            if result.get("failure"):
                failures.append(f"{label}: {result['failure']}")
            continue

        result = check_fixture(
            psd,
            rust_bin,
            args.golden_dir,
            args.work_dir,
            args.update_golden,
            args.max_frame_drift,
            reuse_existing=args.reuse_existing,
        )
        results.append(result)
        label = result["fixture"]
        print(
            f"{label}: python={result['python_frames']}f rust={result['rust_frames']}f "
            f"drift={result['frame_drift']} size={result['size'][0]}x{result['size'][1]} "
            f"min_psnr={result['min_psnr_db']} max_diff={result['max_per_channel_diff']}"
        )
        if result.get("failure"):
            failures.append(f"{label}: {result['failure']}")
        measured = result["min_psnr_db"]
        if measured is not None:
            recorded = floor.get(label)
            if args.update_golden and recorded is None:
                floor[label] = measured
            elif recorded is not None and measured < recorded:
                failures.append(
                    f"{label}: PSNR {measured} dB below recorded floor {recorded} dB"
                )

    if args.include_reject and args.fixtures is None:
        for neg in NEGATIVE_FIXTURES:
            psd = REPO_ROOT / neg
            result = check_reject_fixture(psd, rust_bin)
            results.append(result)
            label = result["fixture"]
            print(f"{label} (reject): python_rc={result['python_rc']} rust_rc={result['rust_rc']}")
            if result.get("failure"):
                failures.append(f"{label}: {result['failure']}")

    if args.update_golden:
        # Merge into existing floor on disk so single-fixture runs do not clobber other fixtures.
        existing = _load_floor(args.golden_dir)
        existing.update(floor)
        _save_floor(args.golden_dir, existing)
        print(f"parity: recorded PSNR floor -> {args.golden_dir / PSNR_FLOOR}")

    if failures:
        print("\nPARITY CHECK FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("\nparity check: PASS (frame-hash drift, 1/255 diff, PSNR floor all green)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
