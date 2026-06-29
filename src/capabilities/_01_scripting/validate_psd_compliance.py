"""
Module: validate_psd_compliance.py

Tujuan:
    Menstandarkan validasi PSD file berdasarkan taxonomy compliance.

Masalah:
    Hasil validasi PSD masih berupa dict ad-hoc tanpa
    tipe domain dari taxonomy.

Solusi:
    PsdComplianceValidator memakai PsdValidationResult taxonomy
    untuk menghasilkan hasil validasi yang konsisten.
"""

from __future__ import annotations


def resolve_compliance_level(raw: str) -> "PsdComplianceLevel":
    """
    Normalisasi string ke PsdComplianceLevel enum.
    Fallback ke member pertama.
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        PsdComplianceLevel,
    )

    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return PsdComplianceLevel(normalized.lower())
    except ValueError:
        try:
            return PsdComplianceLevel[normalized]
        except KeyError:
            return next(iter(PsdComplianceLevel))


def has_critical_issues(result: "PsdValidationResult") -> bool:
    """Cek apakah hasil validasi mengandung issue kritis."""
    if not hasattr(result, "issues"):
        return False
    return any(
        getattr(issue, "severity", "").lower() == "critical" for issue in result.issues
    )


def count_issues(result: "PsdValidationResult") -> int:
    """Hitung jumlah total issue validasi."""
    if not hasattr(result, "issues"):
        return 0
    return len(result.issues)


__all__ = ["resolve_compliance_level", "has_critical_issues", "count_issues"]
