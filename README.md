# PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

## Reference

PRD.md wins on ambiguity.

## Quick Start

| Step | Action | Command |
|------|--------|---------|
| 1 | Install dependencies | `npm ci` |
| 2 | Start dev server | `npm run dev` |
| 3 | Run tests | `npm test -- --run` |
| 4 | Lint packages | `lint-arwaky-cli scan packages/` |
