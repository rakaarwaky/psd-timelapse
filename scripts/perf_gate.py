"""Separately scheduled performance gate for the compositor's CPU stages.

WHY THIS EXISTS (backend performance review, BE-PERF-008)
    The normal pytest gate deliberately excludes ``bench_*`` suites: timing
    assertions inside the unit gate make ordinary tests flaky and still cannot
    report a throughput regression with any confidence. This script is the
    missing, separately scheduled half — it records per-stage wall time and
    peak RSS, calculates p95 across repeated runs, and (only when a threshold
    is supplied) fails on a regression. Schedule it on its own runner; never
    wire it into ``scripts/ci.sh`` or the pytest discovery.

WHAT IT MEASURES (deterministic synthetic workloads + the shipped fixture PSD)
    psd-extraction      decode + RGBA-convert every visible root layer of
                        ``fixtures/sycan-front-shirt.psd`` (BE-PERF-004's
                        path; skipped with a notice when the fixture is absent)
    keyframe-selection  sample ~1.4k frames over a 10k-keyframe action through
                        the scene-scoped index (BE-PERF-001)
    camera-sampling     six camera states over a 120-layer manifest with the
                        scene timeline prebuilt (BE-PERF-005)
    texture-store       64 bounded registry inserts of 256x256 planes — the
                        incremental byte accounting plus the registry lock
                        (BE-PERF-006 / BE-PERF-003 read path)

METHOD (documented so numbers are comparable across runs)
    Hardware          whatever runs the command; printed in the report header
                      (platform, CPU count, Python version). The PRD's p95
                      goal targets a 4-core CI runner — compare like with like.
    Sample count      ``--runs`` timed iterations per stage (default 25),
                      after ``--warmup`` untimed iterations (default 3).
    Cold/warm cache   warm-cache steady state: the warmup absorbs import and
                      first-call costs (PSD decode, index build) so p95
                      reflects repeated frame-path work, which is what a
                      render pays per frame. Pass ``--warmup 0`` to sample
                      cold instead — those numbers include page-cache misses
                      and first insertions and must be read as cold.
    p95               nearest-rank on the sorted timed samples:
                      sorted[ceil(0.95 * n) - 1] — no interpolation, so the
                      reported value is a sample that really occurred.
    Threshold         OFF by default (report-only). The review's open question
                      — which fixture, hardware and p95 value the PRD's
                      "render under 2 seconds" goal pins — is unresolved, so
                      inventing a default budget would manufacture a gate.
                      Pass ``--budget stage=milliseconds`` (repeatable) once a
                      baseline is agreed; the script then exits non-zero when
                      that stage's p95 exceeds its budget.

USAGE
    uv run python scripts/perf_gate.py
    uv run python scripts/perf_gate.py --runs 50 --warmup 5 \
        --budget keyframe-selection=1.5 --budget camera-sampling=4.0 \
        --json perf-gate.json
    uv run python scripts/perf_gate.py --with-rust-benches
        # appends `cargo bench --workspace` output (report-only) after the
        # Python stages; does not extend --budget scope
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import resource
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_PSD = REPO_ROOT / "fixtures" / "sycan-front-shirt.psd"


@dataclass
class StageResult:
    """Timed samples and derived statistics for one gate stage."""

    name: str
    samples_ms: list[float] = field(default_factory=list)
    skipped: str | None = None

    @property
    def p50_ms(self) -> float:
        return _percentile(self.samples_ms, 50)

    @property
    def p95_ms(self) -> float:
        return _percentile(self.samples_ms, 95)

    @property
    def max_ms(self) -> float:
        return max(self.samples_ms)


def _percentile(samples: list[float], percentile: int) -> float:
    """Nearest-rank percentile: a reported value is an observed sample."""
    if not samples:
        return 0.0
    ordered = sorted(samples)
    rank = max(1, math.ceil(percentile / 100.0 * len(ordered)))
    return ordered[rank - 1]


def _peak_rss_mib() -> float:
    """Peak resident set size of this process (ru_maxrss is KiB on Linux)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _time_stage(
    name: str, warmup: int, runs: int, body: Callable[[], None]
) -> StageResult:
    """Run ``body`` warmup + runs times and time only the timed iterations."""
    for _ in range(warmup):
        body()
    result = StageResult(name=name)
    for _ in range(runs):
        started = time.perf_counter()
        body()
        result.samples_ms.append((time.perf_counter() - started) * 1000.0)
    return result


# ── Stage bodies (deterministic workloads; built once, timed many) ──────────


def _stage_psd_extraction() -> Callable[[], None] | None:
    from modules.compositor.src.utility_psd_loader import load_psd_root_layers

    if not FIXTURE_PSD.exists():
        return None
    # Decode happens INSIDE the timed body: this stage measures the extraction
    # cost a scene preparation pays (BE-PERF-004), fixture cold each run.
    return lambda: load_psd_root_layers(FIXTURE_PSD)


def _stage_keyframe_selection() -> Callable[[], None]:
    from modules.compositor.src.utility_design_mockup_motion import (
        keyframe_from_index,
        validated_motion_keyframe_index,
    )

    layer = {
        "motion_keyframes": [
            {"frame": frame, "x": 200.0 + frame * 0.5, "y": 900.0 - frame * 0.25}
            for frame in range(10_000)
        ]
    }
    index = validated_motion_keyframe_index(layer)
    frames = list(range(0, 10_000, 7))

    def _body() -> None:
        for frame in frames:
            keyframe_from_index(index, frame)

    return _body


def _stage_camera_sampling() -> Callable[[], None]:
    from modules.animator.src.utility_animator_silk_easing import silk_ease
    from modules.compositor.src.taxonomy_compositor_vo import CameraTimeline
    from modules.compositor.src.utility_camera_framing import (
        compute_frame_camera_state,
    )

    manifest = [
        {
            "id": f"layer_{index}",
            "name": f"layer {index}",
            "animation_type": "drag" if index % 2 else "brush",
            "visible_range": [index * 40, index * 40 + 39],
        }
        for index in range(120)
    ]
    timeline = CameraTimeline.from_manifest_layers(manifest)
    sampled_frames = [0, 15, 1_200, 2_400, 3_600, 4_785]

    def _body() -> None:
        for frame in sampled_frames:
            compute_frame_camera_state(
                manifest,
                {},
                {},
                frame,
                (1500, 1500),
                (0, 0),
                0.6,
                1800.0,
                ease=silk_ease,
                timeline=timeline,
            )

    return _body


def _stage_texture_store() -> Callable[[], None]:
    from PIL import Image

    from modules.compositor.src.utility_texture_registry import store_texture

    planes = [
        Image.new("RGBA", (256, 256), (index % 255, 64, 128, 255))
        for index in range(64)
    ]

    def _body() -> None:
        # Same keys every run: each insert takes the replacement path through
        # the bounded store, so the registry stays at 64 entries and the
        # accounting/lock cost is what gets measured — not eviction churn.
        for index, plane in enumerate(planes):
            store_texture(f"/tmp/perf-gate/plane-{index:03d}.png", plane)

    return _body


def _build_stages() -> list[tuple[str, Callable[[], None] | None]]:
    return [
        ("psd-extraction", _stage_psd_extraction()),
        ("keyframe-selection", _stage_keyframe_selection()),
        ("camera-sampling", _stage_camera_sampling()),
        ("texture-store-inserts", _stage_texture_store()),
    ]


# ── Reporting ───────────────────────────────────────────────────────────────


def _print_report(results: list[StageResult], runs: int, warmup: int) -> None:
    print("PSD Timelapse performance gate")
    print(
        f"  host: {platform.platform()} | cpus: {platform.machine()} x"
        f"{__import__('os').cpu_count()} | python: {platform.python_version()}"
    )
    print(f"  policy: warmup={warmup} untimed, runs={runs} timed, p95=nearest-rank")
    print(f"  peak RSS after all stages: {_peak_rss_mib():.1f} MiB")
    print()
    header = f"  {'stage':<24} {'p50 ms':>10} {'p95 ms':>10} {'max ms':>10}"
    print(header)
    print(f"  {'-' * (len(header) - 2)}")
    for result in results:
        if result.skipped:
            print(f"  {result.name:<24} {'skipped: ' + result.skipped}")
            continue
        print(
            f"  {result.name:<24} {result.p50_ms:>10.3f}"
            f" {result.p95_ms:>10.3f} {result.max_ms:>10.3f}"
        )
    print()
    print(
        "  PRD p95 render goal: not evaluable here — the end-to-end fixture,"
        " hardware and per-frame threshold are still an open question"
        " (BE-PERF-008)."
    )


def _parse_budgets(raw: list[str]) -> dict[str, float]:
    budgets: dict[str, float] = {}
    for item in raw:
        if "=" not in item:
            raise SystemExit(f"--budget expects stage=milliseconds, got {item!r}")
        stage, _, value = item.partition("=")
        try:
            budgets[stage] = float(value)
        except ValueError:
            raise SystemExit(f"--budget {stage!r} needs a number, got {value!r}")
    return budgets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Record compositor stage p95 timings; optionally enforce budgets."
    )
    parser.add_argument("--runs", type=int, default=25)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument(
        "--budget",
        action="append",
        default=[],
        metavar="STAGE=MILLISECONDS",
        help="fail when STAGE's p95 exceeds MILLISECONDS (repeatable)",
    )
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument(
        "--with-rust-benches",
        action="store_true",
        help=(
            "also invoke `cargo bench --workspace` after the Python stages; "
            "the Rust bench output is appended verbatim to the report. "
            "Report-only like every other stage here — budgets apply to the "
            "Python stages only (they stay report-only until a baseline is agreed)."
        ),
    )
    args = parser.parse_args(argv)
    if args.runs < 1 or args.warmup < 0:
        raise SystemExit("--runs must be >= 1 and --warmup >= 0")
    budgets = _parse_budgets(args.budget)

    results: list[StageResult] = []
    for name, body in _build_stages():
        if body is None:
            results.append(StageResult(name=name, skipped="fixture PSD absent"))
            continue
        results.append(_time_stage(name, args.warmup, args.runs, body))

    _print_report(results, args.runs, args.warmup)

    rust_bench_rc: int | None = None
    if args.with_rust_benches:
        # Report-only: the Rust benches are informational alongside the Python
        # stages, mirroring this script's own no-budget default. They are not
        # wired into the threshold logic — budgets keep their current scope.
        print()
        print("cargo bench --workspace (report-only)")
        proc = subprocess.run(
            ["cargo", "bench", "--workspace", "--release"],
            check=False,
            cwd=REPO_ROOT,
        )
        rust_bench_rc = proc.returncode
        if rust_bench_rc != 0:
            print(f"cargo bench exited {rust_bench_rc}")

    failures: list[str] = []
    for name, budget in budgets.items():
        match = next((r for r in results if r.name == name), None)
        if match is None or match.skipped:
            failures.append(f"unknown or skipped stage in --budget: {name}")
        elif match.p95_ms > budget:
            failures.append(
                f"{name} p95 {match.p95_ms:.3f} ms exceeds budget {budget:.3f} ms"
            )

    if args.json:
        payload = {
            "host": {
                "platform": platform.platform(),
                "python": platform.python_version(),
                "cpu_count": __import__("os").cpu_count(),
            },
            "runs": args.runs,
            "warmup": args.warmup,
            "peak_rss_mib": _peak_rss_mib(),
            "stages": [
                {
                    "name": result.name,
                    "skipped": result.skipped,
                    "samples_ms": result.samples_ms,
                    "p50_ms": result.p50_ms,
                    "p95_ms": result.p95_ms,
                    "max_ms": result.max_ms,
                }
                for result in results
            ],
            "budgets": budgets,
            "failures": failures,
        }
        if args.with_rust_benches:
            payload["rust_benches"] = {
                "exit_code": rust_bench_rc,
                "note": "report-only cargo bench --workspace; informational, not a budget gate",
            }
        args.json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json}")

    if failures:
        print("PERF GATE FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    if budgets:
        print("perf gate: all budgets met")
    else:
        print("perf gate: report-only (no --budget supplied)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
