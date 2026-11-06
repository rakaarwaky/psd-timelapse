# PSD Timelapse — Web UI

## Project Overview

A single web UI for operating the PSD → MP4 pipeline, organised as feature units under `packages/`: `shared/` (API client, state hook, wire VOs, styles), `shell/`, `input/`, `config/`, `run/`, `progress/`, `errors/`, and `output/` are built for the **local** profile; `auth/`, `tenant/`, `upload/`, and `jobs/` are spec-only units for the **hosted** profile (P3, unbuilt). It is a control and observability surface only: every displayed value mirrors the API; the browser never touches Scripting, Animator, Compositor, Renderer, or FFmpeg internals, parses no PSD, and stores no secrets. Stack: Vite + TypeScript + React 19.

## Prerequisites

- Node 24+ and `npm ci` from the repo root.
- The local profile assumes the `psd-api` service (from the repo root venv) running on `127.0.0.1:8000`.

## Reference

PRD.md wins on ambiguity. Architecture: this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Quick Start

| Step | Action | Command |
|------|--------|---------|
| 1 | Install dependencies | `npm ci` |
| 2 | Start dev server | `npm run dev` |
| 3 | Run tests | `npm test -- --run` |
| 4 | Lint packages | `lint-arwaky-cli scan packages/` |
