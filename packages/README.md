# PSD Timelapse — Web UI

## Project Overview

A single web UI for operating the PSD → MP4 pipeline, organised as feature units under `packages/`: `auth/` (login surface), `client/` (typed HTTP/SSE client), `footer/`, `gallery/`, `header/`, `home/`, `psd/` (client-side PSD parser), `queue/`, `shared/` (styles, tokens, session utilities), `shell/` (shared page layout), and `studio/` (interactive workspace). It is a control and observability surface only: every displayed value mirrors the API; the browser never touches Scripting, Animator, Compositor, Renderer, or FFmpeg internals, stores no secrets, and parses no PSD bytes beyond what the `psd/` package exposes. Stack: Vite + TypeScript + React 19.

## Prerequisites

- Node 24+ and `npm ci` from the repo root.
- The local profile assumes the `psd-api` service (from the repo root venv) running on `127.0.0.1:8000`.

## Reference

PRD.md wins on ambiguity. Architecture: this unit follows the AES layer model in [ARCHITECTURE.md](../ARCHITECTURE.md). The AES rule index in that file is enforced by `lint-arwaky-cli`.

## Quick Start

| Step | Action | Command |
|------|--------|---------|
| 1 | Install dependencies | `npm ci` |
| 2 | Start dev server | `npm run dev` |
| 3 | Run tests | `npm test -- --run` |
| 4 | Lint packages | `lint-arwaky-cli scan packages/` |
