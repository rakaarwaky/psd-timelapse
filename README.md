# PSD Timelapse (AES)

Implementation of the Agentic Engineering System (AES) architecture for PSD to Video rendering.

**Status**: ✅ **PRODUCTION READY**
**Version**: 1.0.0
**Last Updated**: 2026-02-23

## Quick Links

- [Production Deployment Guide](DEPLOYMENT.md)
- [Implementation Plan](implementation_plan.md)
- [Phase 1 Completion Report](PHASE1_COMPLETE.md)
- [Project Completion Report](PROJECT_COMPLETE.md)

## Architecture

This project strictly follows the AES Clean Architecture:

1.  **Taxonomy (Core)**: Strategy & Truth (Contracts, DTOs, Entities, Policies)
    - `src/core/_01_taxonomy`
2.  **Infrastructure**: Adapters & Mechanics
    - `src/infrastructure/adapters`
3.  **Bootstrap**: Wiring & Config
    - `src/bootstrap`

## Key Components

- **Ports**: `PsdInputPort`, `FrameOutputPort`, `MonitoringPort`
- **Adapters**: `PsdToolsAdapter`, `FFmpegAdapter`, `RichConsoleAdapter`
- **Entities**: `LayerEntity`, `RenderConfigEntity`
- **Policies**: `TimeLimit`, `ResourceBudget`, `Cleanup`

## Usage

1.  Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

2.  Run the engine (Example):
    ```python
    # See integration tests or bootstrap examples
    ```

## MVP Today Runbook
--------------
Run one command to validate MVP readiness (tests + quality checks + frontend build + backend smoke):

```bash
python3 scripts/run_mvp_preflight.py --profile quick
```

Reports are generated in:

```bash
logs/mvp_preflight/<timestamp>/
```

Run the local demo stack with Docker:

```bash
docker compose up --build backend frontend postgres redis minio
```

Endpoints:

- Frontend: `http://localhost:8080`
- Backend API: `http://localhost:8000`
- Backend health: `http://localhost:8000/api/system/health`
- API Documentation: `http://localhost:8000/docs`

## Production Deployment

### Quick Start (Production)

```bash
# 1. Configure production secrets
cp .env.production .env
nano .env  # Update all secrets (IMPORTANT!)

# 2. Start production stack
docker compose -f docker-compose.production.yml up -d

# 3. Verify deployment
curl https://your-domain.com/api/system/health
```

### Services Available in Production

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | `https://your-domain.com` | Vue 3 Dashboard |
| Backend API | `https://api.your-domain.com` | FastAPI Backend |
| API Docs | `https://api.your-domain.com/docs` | Swagger Documentation |
| Grafana | `https://monitoring.your-domain.com` | Monitoring Dashboards |
| MinIO Console | `https://storage.your-domain.com` | Object Storage UI |

### For Detailed Deployment Instructions

See [DEPLOYMENT.md](DEPLOYMENT.md) for:
- Infrastructure requirements
- Security checklist
- Monitoring & alerting setup
- Backup & disaster recovery
- Troubleshooting guide

## Taxonomy Header Validation

Taxonomy modules are required to have module headers with unique
`Tujuan`, `Masalah`, and `Solusi` sections.

Run validator manually:

```bash
python3 scripts/validate_taxonomy_headers.py
```

Enable local pre-commit hook:

```bash
pip install pre-commit
pre-commit install
```

## Capability Classless Guardrail

Capability layer (`src/core/_02_capabilities`) wajib bebas dari `class` definition.

Run validator manual:

```bash
python3 scripts/validate_capabilities_classless.py
```

Run critical validation suite (validator + test kritikal):

```bash
bash scripts/run_critical_validation.sh
```

## Migration Note

Migrasi capability sudah menggunakan object factory berbasis `SimpleNamespace`
untuk kompatibilitas API tanpa menambah class baru di capability.
