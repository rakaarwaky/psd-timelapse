"""Unit tests for capabilities_validation."""

import pytest

from modules.scripting.src.contract_scripting_protocol import (
    PsdComplianceLevel,
    PsdValidationResult,
    ValidationRule,
)


class TestResolveComplianceLevel:
    def test_strict(self):
        from modules.scripting.src.capabilities_validation import resolve_compliance_level

        result = resolve_compliance_level("strict")
        assert result == PsdComplianceLevel.STRICT

    def test_strict_uppercase(self):
        from modules.scripting.src.capabilities_validation import resolve_compliance_level

        result = resolve_compliance_level("STRICT")
        assert result == PsdComplianceLevel.STRICT

    def test_non_compliant(self):
        from modules.scripting.src.capabilities_validation import resolve_compliance_level

        result = resolve_compliance_level("non_compliant")
        assert result == PsdComplianceLevel.NON_COMPLIANT

    def test_invalid_fallback(self):
        from modules.scripting.src.capabilities_validation import resolve_compliance_level

        result = resolve_compliance_level("invalid_value")
        assert result is not None


class TestHasCriticalIssues:
    def test_no_issues(self):
        from modules.scripting.src.capabilities_validation import has_critical_issues

        result = PsdValidationResult(
            is_valid=True,
            compliance_level=PsdComplianceLevel.STRICT,
            details={},
        )
        assert has_critical_issues(result) is False

    def test_no_issues_attribute(self):
        from modules.scripting.src.capabilities_validation import has_critical_issues

        class FakeResult:
            pass

        assert has_critical_issues(FakeResult()) is False


class TestCountIssues:
    def test_count_zero(self):
        from modules.scripting.src.capabilities_validation import count_issues

        result = PsdValidationResult(
            is_valid=True,
            compliance_level=PsdComplianceLevel.STRICT,
            details={"issues": []},
        )
        assert count_issues(result) == 0

    def test_count_no_attribute(self):
        from modules.scripting.src.capabilities_validation import count_issues

        class FakeResult:
            pass

        assert count_issues(FakeResult()) == 0
