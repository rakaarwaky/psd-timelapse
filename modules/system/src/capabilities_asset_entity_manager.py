"""
Module: manage_asset_entity.py

Tujuan:
    Menyediakan façade untuk operasi CRUD asset entity.

Masalah:
    Interaksi dengan AssetEntity taxonomy tersebar tanpa
    satu titik kontrol yang memakai kontrak entity domain.

Solusi:
    AssetEntityManager memakai AssetEntity taxonomy sebagai
    tipe canonical untuk operasi registrasi dan query asset.
"""

from __future__ import annotations

from src.core._02_capabilities._05_system.system_protocol import (
    AssetEntity,
)


def asset_to_summary(asset: AssetEntity) -> dict:
    """
    Konversi AssetEntity ke summary dict ringkas untuk reporting.
    """
    return {
        "id": str(asset.asset_id),
        "filename": asset.filename,
        "state": asset.state.value,
        "is_loaded": asset.is_loaded,
    }


def is_asset_ready(asset: AssetEntity) -> bool:
    """Cek apakah asset sudah terkonversi dan siap dipakai."""
    return asset.is_loaded and asset.exists


__all__ = ["asset_to_summary", "is_asset_ready"]
