# PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

## Reference

PRD.md wins on ambiguity. Development commands match ci.yml exactly:

```bash
# Tests
npm test -- --run

# Lint / types / architecture
ruff check modules/
ruff format --check modules/
mypy --explicit-package-bases --ignore-missing-imports \
  modules/scripting/src modules/shared/src modules/animator/src
mypy --config-file mypy-system.ini modules/system/src modules/shared/src/system
mypy --config-file mypy-compositor.ini modules/compositor/src
mypy --config-file mypy-renderer.ini modules/renderer/src
mypy --config-file mypy-cli.ini modules/cli/src modules/root_cli_main_entry.py
mypy --config-file mypy-api.ini modules/api/src modules/root_api_main_entry.py
lint-arwaky-cli scan modules/ && lint-arwaky-cli scan packages/
lint-arwaky-cli fix modules/
lint-arwaky-cli fix modules/ --dry-run
```
