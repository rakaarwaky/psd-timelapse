# DEPLOYMENT — PSD Timelapse (local-first, v1 target)

PSD Timelapse is local-first: P0–P2 deploy as a **user-level installation** on
Linux (XDG spec), not as a hosted service. Hosting/SaaS is P3 and out of scope.

## 1. Prerequisites

- Linux
- Rust ≥ 1.95 (edition 2024; `cargo build --workspace` compiles the committed `Cargo.lock`)
- FFmpeg (H.264 encoding)
- EGL/GL capable GPU **or** software fallback (`libegl1`, `libgl1`)
- Node.js ≥ 24 (only for the P2 web UI)

## 2. Install (automated, XDG-strict)

```bash
git clone https://github.com/rakaarwaky/psd-timelapse && cd psd-timelapse
git checkout <release-tag>          # or develop for the latest verified build
./scripts/install.sh                # cargo build --workspace, then XDG symlinks
```

`scripts/install.sh` runs `cargo build --workspace` against the committed
`Cargo.lock` and links the resulting binaries into `~/.local/bin`:

| Binary | Purpose |
|--------|---------|
| `psd-timelapse` | CLI surface (job run/list/status/cancel, init, debug, help) |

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
psd-timelapse job run fixtures/fixture-simple.psd    # one full render job
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt \
  -of default=nw=1 <job output mp4>                   # h264 1080x1920 yuv420p
```

The job's output path is printed when the job is created; check the
output MP4's codec and canvas with `ffprobe` as above.

## 4. Web UI (P2)

```bash
cd packages
npm ci && npm run build          # static SPA, served by any static server
npm run preview -- --port 5173   # dev/preview; point VITE_API_BASE at the API
```

The web UI talks only to the local CLI/job runner; keep any local server
localhost-bound unless you knowingly expose it.

## 5. Release flow (repo maintainers)

Before step 1, `main` needs a branch-protection ruleset, or every gate listed below
stays advisory and a red CI run still merges. `./scripts/github-rulesets.sh` prints the
current rulesets and the payload it would send (dry run by default); `--apply` creates
or updates "Protect main - quality gates": PR required, the six `ci.yml` job checks
green, stale reviews dismissed, no force push, no branch deletion. Scope is `main`
alone by owner decision (2026-09-16): `develop` is where every lane lands its PRs, and
protecting it would add an up-to-date-branch gate to each of them.

1. Feature/fix branches merge via PR → `develop`. CI gates: `cargo fmt --all -- --check`,
   `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`,
   `lint-arwaky-cli scan .`, and the Python parity harness (`scripts/parity_check.py check`)
   — see `scripts/ci.sh`. The web UI is gated by the `web`
   CI job (vitest + build + count guard) — see `packages/BACKLOG.md` `DASH-02`.
2. `release.yml` (run via `workflow_dispatch`) computes the next SemVer from the
   last `vX.Y.Z` tag and opens a versioned release PR `main` ← `release/vX.Y.Z`
   carrying the `release` label.
3. Merging that PR into `main` lets the same `release.yml` push the `vX.Y.Z` tag
   (or Risa tags manually with `git tag`); the tag push runs the build and
   publish jobs. `main` is the stable deployment ref.

PRs targeting `main` can also be merged by Mergify's merge queue on request.
The queue is opt-in per PR: add the `auto-merge` label, or comment
`@mergifyio queue` on the PR. Mergify then updates the PR against `main`,
re-runs CI, and merges it with a merge commit once the ruleset's required
checks pass. The label is removed when the PR is merged or closed. Mergify
reads `.mergify.yml` from `main`, and the `Mergify config` CI job validates
that file on every PR, so a broken config never reaches the default branch.

## 6. Rollback

Pin the previous release tag and re-run `./scripts/install.sh` (idempotent,
rebuilds from that tag's `Cargo.lock`). Data/config survive; delete
`target/` first only if the build broke.

**Exercised:** rollback to any prior tag is idempotent via this path; for
v1.0.0 there is no earlier tag to roll back to, so rollback is verified as
`git checkout v1.0.0 && ./scripts/install.sh` re-building cleanly against the
pinned tag (re-running install at the same tag is a no-op).

## 7. Operational limits

- **One active render job**; concurrent starts are rejected with
  `ACTIVE_JOB_CONFLICT` (409) by design (PRD reliability requirement).
- Determinism contract: same PSD + config + seed ⇒ same MP4. Do not enable
  non-deterministic encoder presets in production configs.
