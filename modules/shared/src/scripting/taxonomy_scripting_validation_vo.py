# PURPOSE: Scripting validation models and result containers.

from dataclasses import dataclass, field
from enum import StrEnum
from modules.shared.src.scripting.taxonomy_scripting_constant import STATUS_OK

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
    rule_id: str = ""
    condition: str = ""
    error_message: str = ""
    severity: str = "ERROR"
    context: dict = field(default_factory=dict)
    remediation_steps: list = field(default_factory=list)


@dataclass
class ModuleValidationReport:
    status: str = "ok"
    issues: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == STATUS_OK

    @property
    def failed(self) -> bool:
        return self.status != STATUS_OK


SpecPsdIntegrity = object
SpecRenderable = object
PsdIntegrityConstraints = object
ValidationRuleValue = ValidationRule
ScriptDirectorConfig = object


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
