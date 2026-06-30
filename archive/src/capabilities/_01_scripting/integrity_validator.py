"""
Module: integrity_validator.py

Tujuan:
    Validasi integritas struktur PSD sebelum diproses lebih lanjut.

Masalah:
    File PSD yang rusak, kosong, atau tidak memiliki layer yang valid dapat menyebabkan kegagalan sistem rendering di tahap akhir.

Solusi:
    Melakukan pemeriksaan awal (sanity check) terhadap metadata dan struktur layer PSD berdasarkan aturan bisnis (constraints).
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    AssetType,
    Err,
    Ok,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    PsdValidationResult,
    ResultBox,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRule,
    ValidationRuleValue,
)


def validate_psd_integrity(
    constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
) -> PsdValidationResult:
    """
    Validate a PSD file against specific integrity constraints and standards.
    """
    # Functional activation of integrity taxonomy
    is_valid = True
    issues = []

    if constraints.min_layers > 0 and not spec.has_minimum_layers:
        is_valid = False
        issues.append("Insufficient layer count")

    return PsdValidationResult(
        is_valid=is_valid,
        compliance_level=PsdComplianceLevel.STRICT
        if is_valid
        else PsdComplianceLevel.NON_COMPLIANT,
        details={"issues": issues, "asset_type": AssetType.PSD},
    )


def verify_plan_integrity(
    rules: list[ValidationRuleValue], plan_spec: SpecRenderable
) -> ResultBox:
    """
    Verify that an animation plan meets all renderable requirements.
    """
    # Functional activation of validation rule taxonomy
    for rule in rules:
        if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
            return ResultBox(Err(f"Validation rule failed: {rule.name}"))

    return ResultBox(Ok("Integrity verified"))
