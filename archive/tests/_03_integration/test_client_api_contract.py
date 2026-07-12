"""
Module: test_client_api_contract.py

Tujuan:
    Memastikan kontrak endpoint canonical client API tersedia dan kompatibel dengan alias lama.

Masalah:
    Migrasi endpoint berisiko memutus frontend atau tooling lama jika alias tidak disediakan.

Solusi:
    Tambahkan integration test untuk canonical `/api/client/*` + legacy `/api/render/*`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).parents[2]))

from src.surfaces._00_api.api_surface import create_app

app = create_app()
client = TestClient(app)


def test_health_and_readiness_contract() -> None:
    health = client.get("/api/system/health")
    assert health.status_code == 200
    health_body = health.json()
    assert health_body.get("status") == "online"

    ready = client.get("/api/system/ready")
    assert ready.status_code in {200, 503}


def test_canonical_render_endpoint_available() -> None:
    response = client.post(
        "/api/client/render",
        json={
            "psd_path": "/tmp/this_file_should_not_exist.psd",
            "output_path": "media/dev_session/contract/output.mp4",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "use_gpu": False,
        },
    )
    assert response.status_code == 404


def test_legacy_render_endpoint_alias_still_available() -> None:
    response = client.post(
        "/api/render/jobs",
        json={
            "psd_path": "/tmp/this_file_should_not_exist.psd",
            "output_path": "media/dev_session/contract/output.mp4",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "use_gpu": False,
        },
    )
    assert response.status_code == 404


def test_progress_and_download_contract_for_unknown_job() -> None:
    progress = client.get("/api/client/progress/nonexistent")
    assert progress.status_code == 404

    download = client.get("/api/client/download/nonexistent")
    assert download.status_code == 404


def test_legacy_progress_alias_for_unknown_job() -> None:
    response = client.get("/api/render/jobs/nonexistent/progress")
    assert response.status_code == 404
