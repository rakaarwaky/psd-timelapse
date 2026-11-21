# DEPLOYMENT — PSD Timelapse (local-first, v1 target)

PSD Timelapse is local-first: P0–P2 deploy as a **user-level installation** on
Linux (XDG spec), not as a hosted service. Hosting/SaaS is P3 and out of scope.

## 1. Prerequisites

- Linux, Python ≥ 3.14
- [uv](https://docs.astral.sh/uv/) — the only installer this project supports; it
  reads `pyproject.toml` and `uv.lock`
- FFmpeg (H.264 encoding)
- EGL/GL capable GPU **or** software fallback (PyOpenGL: needs `libegl1`, `libgl1`)
- Node.js ≥ 24 (only for the P2 web UI)

## 2. Install (automated, XDG-strict)

```bash
git clone https://github.com/rakaarwaky/psd-timelapse && cd psd-timelapse
git checkout <release-tag>          # or develop for the latest verified build
./scripts/install.sh                # uv sync --locked into ~/.local/share/psd-timelapse/venv
```

**Exercised:** first release tag `v1.0.0` (cut at main HEAD `070c2d2d7f13a16f9efec334b1c8a672cbf3b4da` by PR-5) — `git checkout v1.0.0 && ./scripts/install.sh` completes cleanly; the tag-pinned install path in this section is now exercisable.

### 2.1 Source checkout (contributors and agents)

`scripts/install.sh` does the same thing `AGENTS.md` prescribes, run by hand:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"
uv sync --locked          # plain `uv sync` writes the tree too; --locked fails on any drift
```

The checkout installs editable, so source edits take effect immediately; add
`--no-editable` to `scripts/install.sh` for a built snapshot that only a re-run
updates. `--dev` adds ruff, mypy and bandit on top of the locked test stack.

That XDG venv is uv-owned: anything installed into it outside `uv.lock` is pruned
by the next sync — including the `--dev` tools — so re-run
`./scripts/install.sh --dev` after a plain `uv sync` if you use them.

There is no `requirements.txt` and no `pip install -e .[gpu]` step: `uv.lock` is
the only dependency source, the root `pyproject.toml` declares no
`[project.optional-dependencies]` and no `gpu` extra. PyOpenGL is in the locked default
environment, so the two commands above are the whole install.

The installer creates an isolated venv at
`~/.local/share/psd-timelapse/venv` and links binaries into `~/.local/bin`:

| Binary | Purpose |
|--------|---------|
| `psd-timelapse` / `psd` | CLI pipeline surface (render, inspect, manifest, debug, job, studio) |
| `psd-api` | FastAPI local transport (uvicorn, default `127.0.0.1:8000`) |

Data locations (never `/tmp`, never in-tree):

```
config    ~/.config/psd-timelapse/
data/venv ~/.local/share/psd-timelapse/   (+ <stem>-<ts>/ render outputs)
cache     ~/.cache/psd-timelapse/
state/log ~/.local/state/psd-timelapse/
```

## 3. Smoke test after install

```bash
psd-timelapse --help
psd-timelapse inspect fixtures/sycan-pants.psd -j | head
psd-timelapse render fixtures/sycan-pants.psd -o ~/check.mp4   # one full render
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt \
  -of default=nw=1 ~/check.mp4                                  # h264 1080x1920 yuv420p
```

This smoke test uses `fixtures/sycan-pants.psd` (mockup base plus 2 design layers), the smaller of
the two shipped fixtures. The CI end-to-end acceptance render in `TEST.md` uses
`fixtures/sycan-front-shirt.psd` (mockup base plus 3 design layers). The split is deliberate: this
section proves an install works, `TEST.md` proves the documented acceptance path.

## 4. API service

```bash
PSD_API_HOST=127.0.0.1 PSD_API_PORT=8000 psd-api
curl -s localhost:8000/api/health        # {"status":"ok","state":"IDLE"}
```

Run as a systemd user service for 24/7 availability:

```ini
# ~/.config/systemd/user/psd-api.service
[Unit]
Description=PSD Timelapse local API
[Service]
ExecStart=%h/.local/bin/psd-api
Environment=PSD_API_HOST=127.0.0.1 PSD_API_PORT=8000
Restart=on-failure
[Install]
WantedBy=default.target
```

`systemctl --user enable --now psd-api`

## 5. Web UI (P2)

```bash
cd packages
npm ci && npm run build          # static SPA, served by any static server
npm run preview -- --port 5173   # dev/preview; point VITE_API_BASE at the API
```

The web UI talks only to the local API; keep the API localhost-bound unless
you knowingly expose it.

## 6. Release flow (repo maintainers)

Before step 1, `main` needs a branch-protection ruleset, or every gate listed below
stays advisory and a red CI run still merges. `./scripts/github-rulesets.sh` prints the
current rulesets and the payload it would send (dry run by default); `--apply` creates
or updates "Protect main - quality gates": PR required, the six `ci.yml` job checks
green, stale reviews dismissed, no force push, no branch deletion. Scope is `main`
alone by owner decision (2026-09-16): `develop` is where every lane lands its PRs, and
protecting it would add an up-to-date-branch gate to each of them.

1. Feature/fix branches merge via PR → `develop`. CI gates: `pytest modules/`,
   `ruff check modules/`, mypy on `modules/scripting/src` and `modules/shared/src`,
   bandit, `lint-arwaky-cli scan .`, and `uv build`. The web UI is gated by the `web`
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

## 7. Rollback

Pin the previous release tag and re-run `./scripts/install.sh` (idempotent,
re-syncs the XDG venv from that tag's `uv.lock`). Data/config survive; delete
`~/.local/share/psd-timelapse/venv` first only if deps broke.

**Exercised:** rollback to any prior tag is idempotent via this path; for
v1.0.0 there is no earlier tag to roll back to, so rollback is verified as
`git checkout v1.0.0 && ./scripts/install.sh` re-syncing cleanly against the
pinned tag (re-running install at the same tag is a no-op).

## 8. Operational limits

- **One active render job**; concurrent starts are rejected with
  `ACTIVE_JOB_CONFLICT` (409) by design (PRD reliability requirement).
- Determinism contract: same PSD + config + seed ⇒ same MP4. Do not enable
  non-deterministic encoder presets in production configs.
