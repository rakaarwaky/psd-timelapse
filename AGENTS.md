---
trigger: always
description: "PSD Timelapse operational guide. PRD.md wins on ambiguity."
---
# PSD Timelapse

## Runtime

- Python >=3.14. Use the isolated XDG virtualenv set below. In-tree `.venv` is a symlink; do not create another in-tree venv.
- Never use `/tmp` for renders, use the default output path instead.

```bash
python --version
export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"
uv sync
```

## Project Quick Facts

```text
INPUT  = .psd (Adobe Photoshop layer tree)
OUTPUT = .mp4 (H.264, 1080x1920, 30fps, CRF 18)
```

## Project Structure

`modules/` holds Python feature and shared packages; `packages/` holds TypeScript feature units; `crates/` is reserved for Rust.

## Pipeline

```text
PSD → Scripting → Animator → Compositor → Renderer → MP4
        planning    motion      scene graph   raster/encode
                 orchestrated by System Controller
```

## Commands

Every command must match the exact CI gate.

```bash
# Tests
npm test -- --run                     # headless vitest; matches ci.yml "Web UI" Test job

# Lint / types / architecture
ruff check modules/                                   # matches ci.yml "Lint" job
ruff format --check modules/                            # matches ci.yml "Lint" job
mypy --explicit-package-bases --ignore-missing-imports \
  modules/scripting/src modules/shared/src modules/animator/src
mypy --config-file mypy-system.ini modules/system/src modules/shared/src/system
mypy --config-file mypy-compositor.ini modules/compositor/src
mypy --config-file mypy-renderer.ini modules/renderer/src
mypy --config-file mypy-cli.ini modules/cli/src modules/root_cli_main_entry.py
mypy --config-file mypy-api.ini modules/api/src modules/root_api_main_entry.py
lint-arwaky-cli scan modules/ && lint-arwaky-cli scan packages/
lint-arwaky-cli fix modules/
lint-arwaky-cli fix modules/ --dry-run                # preview only
```

## Related Documents

- [PRD.md](PRD.md): product vision, feature matrix, output specs.
- [BACKLOG.md](BACKLOG.md): cross-cutting status plus links to one backlog per feature folder.
- [.agents/rules/RULES_AES.md](.agents/rules/RULES_AES.md): AES rules for naming, imports, roles, orphans.
- [ARCHITECTURE.md](ARCHITECTURE.md): layer hierarchy and dependency direction.
- [DEBUGGING.md](DEBUGGING.md): diagnostic commands and geometry debug.
- [TEST.md](TEST.md): testing guide and acceptance matrix.
- [DEPLOYMENT.md](DEPLOYMENT.md): install, smoke test, API service, release flow.
- [SKILL.md](SKILL.md): lint-arwaky CLI reference.
- [README.md](README.md): workspace structure and dev setup.

---
