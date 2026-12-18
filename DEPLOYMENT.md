# DEPLOYMENT — PSD Timelapse

PSD Timelapse is local-first: P0–P2 deploy as a **user-level installation** on
Linux (XDG spec), not as a hosted service. Hosting/SaaS is P3 and out of scope.

## 1. Prerequisites

- Linux
- Rust ≥ 1.95 (`rustc --version`; edition 2024) — installed via
  [rustup](https://rustup.rs/); the toolchain is owned by cargo
- FFmpeg (H.264 encoding): `ffmpeg`/`ffprobe` on PATH
- EGL/GL capable GPU **or** software fallback (needs `libegl1`, `libgl1`)

## 2. Install (automated, XDG-strict)

```bash
git clone https://github.com/rakaarwaky/psd-timelapse && cd psd-timelapse
git checkout <release-tag>          # or the current branch
./scripts/install.sh                # cargo build --workspace into target/, links into ~/.local/bin
```

The installer builds the committed `Cargo.lock` with `cargo build --workspace`
and links the `psd-timelapse` binary into `~/.local/bin`. There is no Python
toolchain: no `uv`, no `uv.lock`, no virtual environment.

### 2.1 Source checkout (contributors and agents)

`scripts/install.sh` does the same thing `AGENTS.md` prescribes, run by hand:

```bash
cargo build --workspace             # debug build into target/debug
cargo build --release --workspace   # optional: release-optimized binary
```

The build is fully incremental in-tree; source edits take effect on the next
`cargo build`. `./scripts/install.sh --reinstall` purges `target/` first.

The installer creates the XDG layout and links the CLI binary into
`~/.local/bin`:

| Binary | Purpose |
|--------|---------|
| `psd-timelapse` | CLI pipeline surface (job, debug, init) |

Data locations (never `/tmp`, never in-tree):

```
config    ~/.config/psd-timelapse/
data      ~/.local/share/psd-timelapse/   (+ <stem>-<ts>/ render outputs)
cache     ~/.cache/psd-timelapse/
state/log ~/.local/state/psd-timelapse/
```

## 3. Smoke test after install

```bash
psd-timelapse --help
psd-timelapse job run fixtures/fixture-simple.psd
# queues the render and prints the job id and output path;
# the output .mp4 lands under ~/.local/share/psd-timelapse/<stem>-<ts>/
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt \
  -of default=nw=1 ~/check.mp4                                     # h264 1080x1920 yuv420p
```

This smoke test uses `fixtures/fixture-simple.psd`, the smallest shipped
fixture. The CI end-to-end acceptance render in `TEST.md` uses the remaining
fixtures (corrupt/empty reject paths plus the complex fixture). The split is
deliberate: this section proves an install works, `TEST.md` proves the
documented acceptance path.

## 4. CLI usage

```bash
psd-timelapse job run input.psd
psd-timelapse job list
psd-timelapse job status <job-id>
psd-timelapse job cancel <job-id>
psd-timelapse init               # prepare the workspace (.gitignore + .psd -> XDG Data symlink)
```

## 5. Release flow (repo maintainers)

Before step 1, `main` needs a branch-protection ruleset, or every gate listed
below stays advisory and a red CI run still merges. Mergify validates
`.mergify.yml` on every PR, so a broken config never reaches the default
branch.

1. Feature/fix branches merge via PR → `main`. CI gates: `cargo fmt`,
   `cargo clippy`, `cargo test --workspace`, and `lint-arwaky-cli scan .` —
   all driven by `bash scripts/ci.sh` locally and the GitHub `ci.yml` on
   push/PR.
2. `release.yml` (run via `workflow_dispatch`) computes the next SemVer from
   the last `vX.Y.Z` tag and opens a versioned release PR `main` ←
   `release/vX.Y.Z` carrying the `release` label.
3. Merging that PR into `main` lets the same `release.yml` push the `vX.Y.Z`
   tag; the tag push runs the build and publish jobs. `main` is the stable
   deployment ref.

PRs targeting `main` can also be merged by Mergify's merge queue on request.
The queue is opt-in per PR: add the `auto-merge` label, or comment
`@mergifyio queue` on the PR. Mergify then updates the PR against `main`,
re-runs CI, and merges it with a merge commit once the ruleset's required
checks pass. The label is removed when the PR is merged or closed. Mergify
reads `.mergify.yml` from `main`, so a broken config never reaches the
default branch.

## 6. Rollback

Pin the previous release tag and re-run `./scripts/install.sh` (idempotent;
it rebuilds from that tag's `Cargo.lock`). Data/config survive; re-linking
the binary is a no-op if the binary is unchanged.

## 7. Operational limits

- **One active render job**; concurrent starts are rejected with
  `ACTIVE_JOB_CONFLICT` by design (PRD reliability requirement).
- Determinism contract: same PSD + config + seed ⇒ same MP4. Do not enable
  non-deterministic encoder presets in production configs.
