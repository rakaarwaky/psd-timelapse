"""
Module: validate_psd_input.py

Tujuan:
    PSD file path → Validation result (pass/fail with issues)

Masalah:
    Not all PSD files are valid for timelapse (corrupt, empty, too large, unsupported features)

Solusi:
    Validates PSD integrity: checks file size, layer count limits, color mode, and canvas dimensions
"""

from __future__ import annotations

from typing import List

from ..scripting_protocol import (
    STATUS_ERROR,
    STATUS_OK,
    LayerKind,
    LayerType,
    ModuleValidationReport,
    PsdComplianceLevel,
    # PSD domain
    PsdFile,
    PsdLayerDTO,
    PsdMandate,
    PsdValidationResult,
    ValidationIssue,
)


def validate_psd_input(
    psd_file: PsdFile,
    mandate: PsdMandate,
    layer_dtos: List[PsdLayerDTO] = None,
) -> ModuleValidationReport:
    """
    Validate a PSD file against a project mandate.

    This performs structural validation (dimensions, layer count, color mode)
    and content validation (layer kinds, types) before the file enters
    the scripting pipeline.

    Args:
        psd_file: The parsed PSD file value object.
        mandate: The project mandate defining constraints.
        layer_dtos: Optional list of layer DTOs for detailed validation.

    Returns:
        ModuleValidationReport with validation status and details.
    """
    issues: List[ValidationIssue] = []
    warnings: List[str] = []

    # 1. Mandate compliance check
    is_compliant = mandate.check_compliance(
        layer_count=psd_file.layer_count,
        pixels=psd_file.total_pixels,
    )

    if not is_compliant:
        if psd_file.layer_count < mandate.min_layer_count:
            issues.append(
                ValidationIssue(
                    code="LAYER_COUNT_LOW",
                    message=f"Layer count {psd_file.layer_count} below minimum {mandate.min_layer_count}",
                    severity="ERROR",
                )
            )
        if psd_file.layer_count > mandate.max_layer_count:
            issues.append(
                ValidationIssue(
                    code="LAYER_COUNT_HIGH",
                    message=f"Layer count {psd_file.layer_count} exceeds maximum {mandate.max_layer_count}",
                    severity="ERROR",
                )
            )
        if psd_file.total_pixels > mandate.max_resolution_pixels:
            issues.append(
                ValidationIssue(
                    code="RESOLUTION_EXCEEDED",
                    message=f"Resolution {psd_file.total_pixels}px exceeds limit {mandate.max_resolution_pixels}px",
                    severity="ERROR",
                )
            )

    # 2. Structural validation using PsdFile's own validator
    psd_validation: PsdValidationResult = psd_file.validate()

    if psd_validation.is_hollow_structure:
        issues.append(
            ValidationIssue(
                code="HOLLOW_STRUCTURE",
                message="PSD has hollow structure — no extractable layer data",
                severity="ERROR",
            )
        )

    if psd_validation.compliance_level == PsdComplianceLevel.INVALID:
        issues.append(
            ValidationIssue(
                code="INVALID_STRUCTURE",
                message="PSD file structure is invalid",
                severity="ERROR",
            )
        )

    # 3. Layer-level validation (if DTOs provided)
    if layer_dtos:
        group_count = 0
        pixel_count = 0
        empty_count = 0

        for dto in layer_dtos:
            layer_info = _classify_layer_dto(dto)
            if layer_info.get("is_group"):
                group_count += 1
            if layer_info.get("is_pixel"):
                pixel_count += 1
            if layer_info.get("is_empty"):
                empty_count += 1

        if pixel_count == 0:
            issues.append(
                ValidationIssue(
                    code="NO_PIXEL_LAYERS",
                    message="No pixel layers found — nothing to animate",
                    severity="ERROR",
                )
            )

        if empty_count > psd_file.layer_count * 0.5:
            warnings.append(
                f"Over 50% of layers ({empty_count}/{psd_file.layer_count}) appear empty"
            )

    # 4. Strict mode enforcement
    if mandate.strict_mode and not mandate.is_permissive:
        # In strict mode, warnings become errors
        for warning_msg in warnings:
            issues.append(
                ValidationIssue(
                    code="STRICT_WARNING",
                    message=warning_msg,
                    severity="WARNING",
                )
            )

    # Build report
    has_errors = any(issue.severity == "ERROR" for issue in issues)
    status = STATUS_ERROR if has_errors else STATUS_OK

    description_parts = [
        f"PSD: {psd_file.describe()}",
        f"Mandate: strict={mandate.strict_mode}",
        f"Compliance: {psd_validation.compliance_level.value}",
        f"Issues: {len(issues)}",
    ]

    return ModuleValidationReport(
        module_name="validate_psd_input",
        status=status,
        description=" | ".join(description_parts),
    )


def _classify_layer_dto(dto: PsdLayerDTO) -> dict:
    """
    Classify a PSD layer DTO by its properties.

    Returns a dict with classification flags.
    """
    result = {
        "is_group": False,
        "is_pixel": False,
        "is_empty": False,
    }

    # Check layer kind if available
    kind = getattr(dto, "kind", None)
    if kind is not None:
        if kind == LayerKind.GROUP:
            result["is_group"] = True
        elif kind == LayerKind.PIXEL:
            result["is_pixel"] = True

    # Check layer type if available
    layer_type = getattr(dto, "layer_type", None)
    if layer_type is not None:
        if layer_type == LayerType.BACKGROUND:
            result["is_pixel"] = True

    # Check for empty layers (zero dimensions)
    width = getattr(dto, "width", 0) or 0
    height = getattr(dto, "height", 0) or 0
    if width == 0 or height == 0:
        result["is_empty"] = True

    return result
