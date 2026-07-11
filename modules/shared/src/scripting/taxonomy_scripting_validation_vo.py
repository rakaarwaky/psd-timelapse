# PURPOSE: Scripting validation models and result containers.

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
class Ok:
    value: object


@dataclass
class Err:
    error: object


@dataclass
class ResultBox:
    inner: object


@dataclass
class ValidationRule:
    rule_id: RuleIdVO = field(default_factory=lambda: RuleIdVO(""))
    condition: ConditionVO = field(default_factory=lambda: ConditionVO(""))
    error_message: ErrorMessageVO = field(default_factory=lambda: ErrorMessageVO(""))
    severity: SeverityVO = field(default_factory=SeverityVO)
    context: dict = field(default_factory=dict)
    remediation_steps: list = field(default_factory=list)


@dataclass
class ModuleValidationReport:
    status: StatusVO = field(default_factory=StatusVO)
    issues: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == STATUS_OK

    @property
    def failed(self) -> bool:
        return self.status != STATUS_OK


SpecPsdIntegrity = dict
SpecRenderable = dict
PsdIntegrityConstraints = dict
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
