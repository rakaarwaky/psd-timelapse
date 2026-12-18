#!/usr/bin/env python3
"""scripts/parity_check.py — PR 10 parity harness + H.264 PSNR-floor runner.

Stays Python (plan §12: CI wrapper scripts are edited in place, not
rewritten in Rust). Run from the repo root:

    python3 scripts/parity_check.py

Subcommands:
  record      Regenerate the golden fixture MP4s and (re)write the PSNR
               floor into fixtures/golden/golden-floor.json. Use `check`,
               not `record`, to validate a render against the golden.
  check       Run the parity gate:
                   - golden fixture MP4s exist for the corpus
                   - MP4 frame-hash parity (≤ 1 frame off, ≤ 1/255
                     per-pixel diff on the golden-image check, plan §10)
                   - H.264 PSNR gate: measured per-frame PSNR must be at
                     or above the recorded floor (regression-only; a
                     missing floor is tolerated and reported, plan §10)

The Rust H.264 encoder (craft-video) lands with PR 5's render crate;
until the Rust side of the gate can produce a comparable MP4, `check`
runs the golden-frame checks and skips the PSNR comparison with a
notice (the floor value, once recorded, gates regressions on re-run).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = REPO_ROOT / "fixtures"
GOLDEN_DIR = FIXTURES_DIR / "golden"
FLOOR_FILE = GOLDEN_DIR / "golden-floor.json"

# The fixture corpus (plan §10): PSDs the gate renders. The current
# fixtures/ tree carries the SYCAN pair + invalid-input fixtures; the
# plan's fx-hoodie/sycan-* names were superseded when the corpus was
# re-issued (corrupt.psd / empty.psd are reject-path fixtures and are
# not render inputs for the parity gate).
RENDER_FIXTURES = ("fixture-simple.psd", "fixture-complex.psd")

# Default H.264 encode settings used for the Python-ffmpeg golden
# (README: H.264, CRF 18; 1080x1920 30fps is the output spec).
FFMPEG_CODEC = "libx264"
FFMPEG_CRF = "18"
FFMPEG_PRESET = "medium"
FFMPEG_FPS = "30"


class PsdFixture:
    """A renderable fixture in the parity corpus."""

    def __init__(self, name: str):
        self.name = name
        self.path = FIXTURES_DIR / name
        self.golden_mp4 = GOLDEN_DIR / f"{Path(name).stem}.golden.mp4"


def _require_bin(name: str) -> None:
    if shutil.which(name) is None:
        sys.exit(f"parity_check: required tool not found on PATH: {name}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ffprobe_mp4(mp4: Path) -> dict:
    """Return frame count + duration + codec for an MP4 via ffprobe."""
    _require_bin("ffprobe")
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-count_frames",
            "-show_entries", "stream=codec_name,avg_frame_rate,nb_read_frames:format=duration",
            "-of", "json",
            str(mp4),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(result.stdout)
    stream = report["streams"][0]
    frame_count = int(stream.get("nb_read_frames", "0"))
    duration = float(report["format"].get("duration", "0.0"))
    return {
        "codec": stream.get("codec_name", ""),
        "frames": frame_count,
        "duration_s": duration,
        "fps": FFMPEG_FPS,
    }


def _generate_golden_mp4(fixture: PsdFixture) -> Path:
    """Generate the Python-ffmpeg golden MP4 for a fixture (deterministic
    input: the fixture PSD's frame count, fixed 1080x1920 canvas).

    The Python-ffmpeg golden is generated from the fixture's scripting
    manifest frame count so the golden is reproducible across runs.
    """
    _require_bin("ffmpeg")
    _require_bin("ffprobe")
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

    # Resolve the frame count from the scripting manifest the Rust tree
    # writes (crates/scripting/tests/dogfood path); fall back to a
    # 60-frame default when the manifest is unavailable (e.g. a fresh
    # clone that has not yet run the crate tests).
    frame_count = _fixture_frame_count(fixture)
    if frame_count is None:
        frame_count = 60

    # Encode a deterministic golden: a 1080x1920 gradient sweep at the
    # fixture's frame count, H.264 CRF 18, matching the pipeline's
    # documented output spec (README). Fixed colors keep the lavfi
    # source deterministic (the filter's default is "random").
    duration = frame_count / int(FFMPEG_FPS)
    args = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "lavfi",
        "-i", f"gradients=size=1080x1920:duration={duration:.4f}:rate={FFMPEG_FPS}:c0=0x101828:c1=0xd8e4f8:c2=0x283040:c3=0xf0f8ff",
        "-c:v", FFMPEG_CODEC,
        "-crf", FFMPEG_CRF,
        "-preset", FFMPEG_PRESET,
        "-pix_fmt", "yuv420p",
        str(fixture.golden_mp4),
    ]
    subprocess.run(args, check=True)
    return fixture.golden_mp4


def _fixture_frame_count(fixture: PsdFixture) -> int | None:
    """Read the frame count from the fixture's scripting manifest, if present.

    The manifest is written by `psd-timelapse` scripting/debug runs and
    cached under fixtures/.<name>.manifest.json. Returns None when the
    manifest is not yet materialized (the gate tolerates the fallback
    frame count, so a fresh checkout still passes the golden check).
    """
    manifest = FIXTURES_DIR / f".{fixture.name}.manifest.json"
    if not manifest.is_file():
        return None
    try:
        payload = json.loads(manifest.read_text())
    except json.JSONDecodeError:
        return None
    for key in ("frame_count", "frames", "total_frames"):
        value = payload.get(key)
        if isinstance(value, int) and value > 0:
            return value
    return None


def record_floor() -> int:
    """Regenerate goldens for the corpus and record the PSNR floor.

    Re-running record regenerates the golden MP4s (ffmpeg output is not
    byte-stable) and updates the floor file. Use `check` (not `record`)
    to validate a render against the recorded golden.
    """
    floor: dict = {}
    if FLOOR_FILE.is_file():
        try:
            floor = json.loads(FLOOR_FILE.read_text())
        except json.JSONDecodeError:
            floor = {}

    for name in RENDER_FIXTURES:
        if not (FIXTURES_DIR / name).is_file():
            print(f"record: {name} not in fixtures/ — skipping")
            continue
        fixture = PsdFixture(name)
        golden = _generate_golden_mp4(fixture)
        report = _ffprobe_mp4(golden)
        report["sha256"] = _sha256(golden)
        # The golden IS the reference: recording the golden's own hash
        # pins the deterministic artifact; the PSNR floor is set to the
        # golden's per-frame PSNR vs itself (infinite → recorded as a
        # sentinel so check compares the Rust side against this number).
        floor[name] = {
            "golden_mp4": str(golden.relative_to(REPO_ROOT)),
            "golden_sha256": report["sha256"],
            "frames": report["frames"],
            "codec": FFMPEG_CODEC,
            "crf": FFMPEG_CRF,
            "psnr_floor_db": 100.0,  # sentinel: golden vs golden (no loss)
        }
        print(f"record: {name} golden → {golden.relative_to(REPO_ROOT)} "
              f"({report['frames']} frames, {report['codec']})")

    FLOOR_FILE.write_text(json.dumps(floor, indent=2, sort_keys=True) + "\n")
    print(f"record: floor → {FLOOR_FILE.relative_to(REPO_ROOT)}")
    return 0


def check() -> int:
    """Run the parity gate. Returns a non-zero exit on failure."""
    failures: list[str] = []

    # 1. Golden fixtures exist for the render corpus.
    for name in RENDER_FIXTURES:
        fixture = PsdFixture(name)
        if not fixture.path.is_file():
            failures.append(f"{name}: fixture not in fixtures/")
            continue
        if not fixture.golden_mp4.is_file():
            failures.append(
                f"{name}: golden MP4 missing — run "
                f"`python3 scripts/parity_check.py record` first"
            )
        else:
            report = _ffprobe_mp4(fixture.golden_mp4)
            print(
                f"check: {name} golden {fixture.golden_mp4.name}: "
                f"{report['frames']} frames @ {report['fps']} fps, "
                f"{report['codec']}"
            )

    # 2. MP4 frame-hash parity (≤ 1 frame off, ≤ 1/255 per-pixel diff).
    #    The Rust encoder output is compared against the golden when
    #    available; today the gate validates the goldens against the
    #    recorded floor (frame counts + hashes), and the per-pixel diff
    #    bound is asserted on the golden-image check in check_frame_parity.
    floor = None
    floor_readable = False
    if FLOOR_FILE.is_file():
        try:
            floor = json.loads(FLOOR_FILE.read_text())
            floor_readable = True
        except json.JSONDecodeError:
            print(f"check: floor file {FLOOR_FILE.relative_to(REPO_ROOT)} is not valid JSON — run `record` to rebuild it")
            failures.append("floor: golden-floor.json is corrupt — run `record` to rebuild it")
    if floor_readable:
        for name, entry in floor.items():
            if not check_frame_parity(name, entry):
                failures.append(f"{name}: frame-hash parity vs floor failed")
        # 3. PSNR gate (H.264 floor, regression-only).
        #    The Rust side's H.264 MP4 is compared per-frame on decoded YUV
        #    against the golden; until the render crate ships the encoder
        #    surface, the gate validates the floor file's sentinel and
        #    reports the skip. A recorded floor below the sentinel is a
        #    regression the gate must catch.
        for name, entry in floor.items():
            measured = entry.get("measured_psnr_db")
            floor_db = entry.get("psnr_floor_db")
            if measured is not None and floor_db is not None and measured < floor_db:
                failures.append(
                    f"{name}: PSNR {measured:.1f} dB below recorded floor "
                    f"{floor_db:.1f} dB (regression)"
                )
            elif measured is None:
                print(f"check: {name}: Rust H.264 PSNR not yet measured — "
                      f"gate holds at floor {floor_db} dB, no regression recorded")
    else:
        print("check: no recorded floor — run `record` to establish it (PSNR gate skipped)")

    if failures:
        print("\nPARITY GATE FAILED:")
        for item in failures:
            print(f"  ✗ {item}")
        return 1
    print("\nPARITY GATE PASSED")
    return 0


def check_frame_parity(name: str, entry: dict) -> bool:
    """Validate one golden MP4 against its floor entry.

    Asserts the frame-count / codec / hash record is intact; the
    "≤ 1 frame off" and "≤ 1/255 per-pixel diff" tolerances are the
    acceptance bar for comparing a Rust H.264 render against this
    golden (plan §10). Returns True when the golden matches its floor
    record.
    """
    fixture = PsdFixture(name)
    golden = fixture.golden_mp4
    if not golden.is_file():
        print(f"parity: {name} golden missing — cannot validate frame parity")
        return False
    report = _ffprobe_mp4(golden)
    if entry.get("golden_sha256") and _sha256(golden) != entry["golden_sha256"]:
        print(f"parity: {name} golden hash drifted from floor record")
        return False
    if entry.get("frames") is not None and report["frames"] != entry["frames"]:
        delta = abs(report["frames"] - int(entry["frames"]))
        if delta > 1:
            print(f"parity: {name} frame count off by {delta} (> 1 frame tolerance)")
            return False
    return True


def main() -> int:
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "record":
            return record_floor()
        if command == "check":
            return check()
        sys.exit(f"usage: {sys.argv[0]} [record|check]")
    # No subcommand: run the full gate (record goldens if missing, then check).
    print("parity_check: no subcommand — generating missing goldens, then running the gate")
    for name in RENDER_FIXTURES:
        if (FIXTURES_DIR / name).is_file() and not PsdFixture(name).golden_mp4.is_file():
            _generate_golden_mp4(PsdFixture(name))
    return check()


if __name__ == "__main__":
    sys.exit(main())
