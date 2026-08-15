# PURPOSE: Scripting validation models and result containers.

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from modules.shared.src.scripting.taxonomy_scripting_constant import STATUS_OK


@dataclass(frozen=True)
class RuleIdVO:
    """Unique identifier for a validation rule."""
    value: str


@dataclass(frozen=True)
class ConditionVO:
    """Validation condition expression."""
    value: str


@dataclass(frozen=True)
class ErrorMessageVO:
    """Error message value object."""
    value: str


@dataclass(frozen=True)
class SeverityVO:
    """Validation severity level."""
    value: str = "ERROR"


@dataclass(frozen=True)
class StatusVO:
    """Validation status value object."""
    value: str = STATUS_OK

class PsdComplianceLevel(StrEnum):
    STRICT = "strict"
    NON_COMPLIANT = "non_compliant"


@dataclass
class ResultBox:
    inner: object = None


@dataclass
class Ok(ResultBox):
    value: object = None

    def __post_init__(self) -> None:
        self.inner = self.value


@dataclass
class Err(ResultBox):
    error: object = None

    def __post_init__(self) -> None:
        self.inner = self.error


@dataclass
class ValidationRule:
    rule_id: RuleIdVO | str = field(default_factory=lambda: RuleIdVO(""))
    condition: ConditionVO | str = field(default_factory=lambda: ConditionVO(""))
    error_message: ErrorMessageVO | str = field(default_factory=lambda: ErrorMessageVO(""))
    severity: SeverityVO | str = field(default_factory=SeverityVO)
    context: dict[str, object] = field(default_factory=dict)
    remediation_steps: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.rule_id, str):
            self.rule_id = RuleIdVO(self.rule_id)
        if isinstance(self.condition, str):
            self.condition = ConditionVO(self.condition)
        if isinstance(self.error_message, str):
            self.error_message = ErrorMessageVO(self.error_message)
        if isinstance(self.severity, str):
            self.severity = SeverityVO(self.severity)

    @property
    def name(self) -> str:
        rule_id = self.rule_id.value if isinstance(self.rule_id, RuleIdVO) else self.rule_id
        return rule_id

    def validate(self, plan_spec: Mapping[str, object]) -> bool:
        """Evaluate the supported render-plan rule contracts."""
        condition = self.condition.value if isinstance(self.condition, ConditionVO) else self.condition
        if condition == "always_true":
            return True
        if self.name == "FRAME_COVERAGE":
            expected = self.context.get("total_frames")
            covered = plan_spec.get("covered_frames")
            return isinstance(expected, int) and isinstance(covered, int) and covered >= expected
        if self.name == "NO_OVERLAP":
            return plan_spec.get("has_overlap") is not True
        if self.name == "DURATION_LIMIT":
            maximum = self.context.get("max_duration")
            actual = plan_spec.get("duration_seconds")
            return (
                isinstance(maximum, (int, float))
                and isinstance(actual, (int, float))
                and actual <= maximum
            )
        if self.name == "HIGH_COMPLEXITY":
            return True
        return False


@dataclass
class ModuleValidationReport:
    module_name: str = ""
    passed_checks: int = 0
    failed_checks: int = 0
    errors: list[str] = field(default_factory=list)
    checks: dict[str, str] = field(default_factory=dict)

    @classmethod
    def passed(
        cls, module_name: str, checks: dict[str, str] | None = None
    ) -> "ModuleValidationReport":
        return cls(module_name=module_name, passed_checks=1, checks=checks or {})

    @classmethod
    def failed(
        cls,
        module_name: str,
        errors: list[str] | None = None,
        checks: dict[str, str] | None = None,
    ) -> "ModuleValidationReport":
        return cls(
            module_name=module_name,
            failed_checks=1,
            errors=errors or [],
            checks=checks or {},
        )


SpecPsdIntegrity = Mapping[str, object]
SpecRenderable = Mapping[str, object]
PsdIntegrityConstraints = Mapping[str, object]
ValidationRuleValue = ValidationRule
ScriptDirectorConfig = dict


__all__ = [
    "PsdComplianceLevel",
    "Ok",
    "Err",
    "ResultBox",
    "ValidationRule",
    "ModuleValidationReport",
    "SpecPsdIntegrity",
    "SpecRenderable",
    "PsdIntegrityConstraints",
    "ValidationRuleValue",
    "ScriptDirectorConfig",
]
