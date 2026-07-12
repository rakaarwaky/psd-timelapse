# PURPOSE: Protocol for PSD validation capabilities.
# ScriptingValidation and any other capability performing PSD compliance
# checks must implement this protocol.

from abc import ABC, abstractmethod
from collections.abc import Sequence

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import PsdValidationResult, MessageVO
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ModuleValidationReport,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    ResultBox,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRuleValue,
)


class PsdValidatorProtocol(ABC):
    """Protocol for PSD validation capabilities.

    Defines the contract for compliance resolution, integrity checks,
    and module-level validation reporting.
    """

    @staticmethod
    @abstractmethod
    def validate_psd_layers(layers: Sequence[VisualLayer]) -> Sequence[VisualLayer]:
        """Sanitize and validate PSD visual layers."""
        ...

    @staticmethod
    @abstractmethod
    def resolve_compliance_level(raw: MessageVO) -> PsdComplianceLevel:
        """Resolve a raw message into a PsdComplianceLevel enum value."""
        ...

    @staticmethod
    @abstractmethod
    def validate_psd_integrity(
        constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
    ) -> PsdValidationResult:
        """Validate PSD structural integrity against given constraints."""
        ...

    @staticmethod
    @abstractmethod
    def verify_plan_integrity(
        rules: Sequence[ValidationRuleValue], plan_spec: SpecRenderable
    ) -> ResultBox:
        """Verify that a render plan satisfies all validation rules."""
        ...

    @staticmethod
    @abstractmethod
    def validate_module() -> ModuleValidationReport:
        """Run module-level health checks and return a validation report."""
        ...
