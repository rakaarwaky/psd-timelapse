"""Merged concern module: capabilities_support. Consolidates: capabilities_auth, capabilities_departments, capabilities_entity_mapper, capabilities_code_promoter, capabilities_task_processor, capabilities_type_guards, capabilities_media_output_service."""

from __future__ import annotations


# ---- from capabilities_auth.py ----


import base64
import hashlib
import json
import secrets
import time
from typing import Dict, Optional, Union

try:
    from .infrastructure_config_settings import ConfigLoader

    config = ConfigLoader()
except ImportError:
    config = None
    print("Warning: Config module not found")

try:
    import jwt

    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    print("Warning: PyJWT not installed. JWT functionality limited.")


class AuthManager:
    """
    Authentication and authorization manager.
    Handles API keys, JWT tokens, and basic authentication.
    """

    def __init__(self):
        """Initialize AuthManager with configuration."""
        if config:
            self.api_key = config.get(
                "security.api_key", "default-key-change-in-production"
            )
            self.jwt_secret = config.get(
                "security.jwt_secret", "default-jwt-secret-change-in-production"
            )
            self.jwt_algorithm = config.get("security.jwt_algorithm", "HS256")
            self.token_expiry = config.get("security.token_expiry_hours", 24) * 3600
        else:
            self.api_key = "default-key-change-in-production"
            self.jwt_secret = "default-jwt-secret-change-in-production"
            self.jwt_algorithm = "HS256"
            self.token_expiry = 24 * 3600

    def verify_api_key(self, api_key: str) -> bool:
        """
        Verify if the provided API key matches the configured one.

        Args:
            api_key: The API key to verify

        Returns:
            bool: True if valid, False otherwise
        """
        if not api_key:
            return False

        # Use constant-time comparison to prevent timing attacks
        from .crypto import crypto

        stored_hash = crypto.hash_password(self.api_key)[:64]  # Get hash part only
        provided_hash = crypto.hash_password(api_key)[:64]

        # secrets.compare_digest for constant-time comparison
        return secrets.compare_digest(stored_hash, provided_hash)

    def create_jwt(self, payload: Dict, expires_in: Optional[int] = None) -> str:
        """
        Create a JWT token with the given payload.

        Args:
            payload: Dictionary of claims to include in the JWT
            expires_in: Expiry time in seconds (defaults to configured value)

        Returns:
            str: JWT token
        """
        if not JWT_AVAILABLE:
            return self._create_basic_token(payload)

        # Create a copy of payload to avoid modifying the original
        token_payload = payload.copy()

        # Set expiration
        if expires_in is None:
            expires_in = self.token_expiry

        token_payload["exp"] = int(time.time()) + expires_in
        token_payload["iat"] = int(time.time())

        try:
            token = jwt.encode(
                token_payload, self.jwt_secret, algorithm=self.jwt_algorithm
            )
            return token
        except Exception as e:
            print(f"Error creating JWT: {e}")
            return self._create_basic_token(payload)

    def verify_jwt(self, token: str) -> Union[Dict, None]:
        """
        Verify a JWT token and return its payload if valid.

        Args:
            token: JWT token to verify

        Returns:
            Union[Dict, None]: Payload if valid, None otherwise
        """
        if not JWT_AVAILABLE:
            return self._verify_basic_token(token)

        try:
            payload = jwt.decode(
                token, self.jwt_secret, algorithms=[self.jwt_algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            print("JWT token has expired")
            return None
        except jwt.InvalidTokenError as e:
            print(f"Invalid JWT token: {e}")
            return None

    def _create_basic_token(self, payload: Dict) -> str:
        """
        Create a basic token (fallback when JWT is not available).
        NOT SECURE for production - only for demonstration.
        """
        # Add timestamp
        payload["timestamp"] = int(time.time())

        # Convert to JSON and base64 encode
        json_str = json.dumps(payload)
        encoded = base64.urlsafe_b64encode(json_str.encode("utf-8")).decode("utf-8")

        # Add simple signature (for demo only)
        signature = hashlib.sha256(
            (encoded + self.jwt_secret).encode("utf-8")
        ).hexdigest()[:16]

        return f"{encoded}.{signature}"

    def _verify_basic_token(self, token: str) -> Union[Dict, None]:
        """
        Verify a basic token (fallback when JWT is not available).
        NOT SECURE for production - only for demonstration.
        """
        try:
            parts = token.split(".")
            if len(parts) != 2:
                return None

            encoded, signature = parts

            # Verify signature
            expected_signature = hashlib.sha256(
                (encoded + self.jwt_secret).encode("utf-8")
            ).hexdigest()[:16]
            if not secrets.compare_digest(signature, expected_signature):
                return None

            # Decode payload
            json_str = base64.urlsafe_b64decode(encoded + "==").decode("utf-8")
            payload = json.loads(json_str)

            # Check expiration (if present)
            if "timestamp" in payload:
                age = time.time() - payload["timestamp"]
                if age > self.token_expiry:
                    return None

            return payload
        except Exception:
            return None

    def create_api_key(self, identifier: str) -> str:
        """
        Create a new API key for the given identifier.

        Args:
            identifier: Unique identifier for the API key

        Returns:
            str: Generated API key
        """
        from .crypto import crypto

        # Generate a secure random key
        key = crypto.generate_token(32)

        # Store the hash of the key (in production, this would go to a database)
        key_hash = crypto.hash_password(key)

        # In production, store identifier:key_hash in a secure database
        print(f"API Key created for {identifier}: {key}")
        print(f"Store this hash in your database: {key_hash}")

        return key

    def validate_permissions(
        self, token_payload: Dict, required_permissions: list
    ) -> bool:
        """
        Validate if token payload has required permissions.

        Args:
            token_payload: Decoded JWT payload
            required_permissions: List of required permission strings

        Returns:
            bool: True if all permissions are present
        """
        if not token_payload:
            return False

        user_permissions = token_payload.get("permissions", [])

        # Check if all required permissions are present
        return all(perm in user_permissions for perm in required_permissions)


# Create a default instance for easy import
auth_manager = AuthManager()


# ---- from capabilities_departments.py ----


from types import MethodType, SimpleNamespace
from typing import Any


# ============================================================
# Department: Analysis
# ============================================================


def _Dept_Analysis____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Analysis"


def _Dept_Analysis__analyze_input(self, filename: str) -> Any:
    RawInput = self.minister.import_raw_input_def(self.name)
    input_obj = RawInput(filename=filename, size_mb=50.0)
    print(f"   [Dept Analysis] Analyzing {input_obj.filename}...")
    AnalysisReport = self.minister.import_analysis_report_def(self.name)
    return AnalysisReport(
        complexity_score=99, detected_layers=["bg", "hero", "particles"]
    )


def Dept_Analysis(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Analysis`."""
    _obj = SimpleNamespace(_capability_name="Dept_Analysis")
    setattr(_obj, "analyze_input", MethodType(_Dept_Analysis__analyze_input, _obj))
    _Dept_Analysis____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Planning
# ============================================================


def _Dept_Planning____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Planning"


def _Dept_Planning__create_plan(self, analysis_report: Any) -> Any:
    print(
        f"   [Dept Planning] Planning for {len(analysis_report.detected_layers)} layers."
    )
    ProductionPlan = self.minister.import_production_plan_def(self.name)
    return ProductionPlan(steps=["intro", "loop", "outro"], estimated_duration=15.0)


def Dept_Planning(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Planning`."""
    _obj = SimpleNamespace(_capability_name="Dept_Planning")
    setattr(_obj, "create_plan", MethodType(_Dept_Planning__create_plan, _obj))
    _Dept_Planning____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Generation
# ============================================================


def _Dept_Generation____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Generation"


def _Dept_Generation__generate_assets(self, plan: Any) -> Any:
    print(f"   [Dept Generation] Generating {len(plan.steps)} steps...")
    RenderAssets = self.minister.get_render_assets_def(self.name)
    return RenderAssets(
        frame_files=["f001.png", "f002.png", "f003.png"], total_size=120.5
    )


def Dept_Generation(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Generation`."""
    _obj = SimpleNamespace(_capability_name="Dept_Generation")
    setattr(
        _obj, "generate_assets", MethodType(_Dept_Generation__generate_assets, _obj)
    )
    _Dept_Generation____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Execution
# ============================================================


def _Dept_Execution____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Execution"


def _Dept_Execution__execute_final(self, assets: Any) -> str:
    count = len(assets.frame_files)
    print(
        f"   [Dept Execution] Rendering {count} frames (Size: {assets.total_size}MB)..."
    )
    return "FINAL_DELIVERY_V2.mp4"


def Dept_Execution(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Execution`."""
    _obj = SimpleNamespace(_capability_name="Dept_Execution")
    setattr(_obj, "execute_final", MethodType(_Dept_Execution__execute_final, _obj))
    _Dept_Execution____init__(_obj, *args, **kwargs)
    return _obj


# ---- from capabilities_entity_mapper.py ----


from dataclasses import asdict, is_dataclass
from typing import Any, Dict, List, Type, TypeVar

from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity
from src.core._02_capabilities._05_system.system_protocol import RenderConfigEntity  # UNRESOLVED

TEntity = TypeVar("TEntity")
TDto = TypeVar("TDto")

# ============================================================
# Generic Mapper Functions
# ============================================================


def serialize_value(value: Any) -> Any:
    """Serialize a value for JSON compatibility."""
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [serialize_value(v) for v in value]

    if hasattr(value, "to_dict"):
        return value.to_dict()

    if is_dataclass(value):
        return asdict(value)  # type: ignore[arg-type]

    return str(value)


def to_dto(entity: Any) -> Dict[str, Any]:
    """
    Convert entity to dictionary/DTO representation.
    """
    if hasattr(entity, "to_dict"):
        return entity.to_dict()

    if is_dataclass(entity):
        return asdict(entity)  # type: ignore[arg-type]

    if hasattr(entity, "__dict__"):
        result = {}
        for key, value in entity.__dict__.items():
            if not key.startswith("_"):
                result[key] = serialize_value(value)
        return result

    raise ValueError(f"Cannot convert {type(entity).__name__} to DTO")


def from_dto(dto: Dict[str, Any], entity_class: Type[TEntity]) -> TEntity:
    """
    Convert dictionary/DTO to entity.
    """
    if hasattr(entity_class, "from_dict"):
        return entity_class.from_dict(dto)  # type: ignore[attr-defined]

    return entity_class(**dto)


def to_dto_list(entities: List[Any]) -> List[Dict[str, Any]]:
    """Convert list of entities to list of DTOs."""
    return [to_dto(entity) for entity in entities]


def from_dto_list(
    dtos: List[Dict[str, Any]], entity_class: Type[TEntity]
) -> List[TEntity]:
    """Convert list of DTOs to list of entities."""
    return [from_dto(dto, entity_class) for dto in dtos]


# ============================================================
# Specialized Mapper Functions
# ============================================================


def layer_to_dto(entity: LayerEntity) -> Dict[str, Any]:
    """Convert LayerEntity with special handling."""
    result = to_dto(entity)

    # Add computed fields
    if hasattr(entity, "bounds"):
        result["has_bounds"] = entity.bounds is not None

    if hasattr(entity, "children"):
        result["child_count"] = len(entity.children) if entity.children else 0

    return result


def render_config_to_dto(entity: RenderConfigEntity) -> Dict[str, Any]:
    """Convert RenderConfigEntity with validation."""
    result = to_dto(entity)

    # Add validation status
    result["is_valid"] = _validate_config(result)

    return result


def _validate_config(config: Dict[str, Any]) -> bool:
    """Validate render configuration."""
    required = ["width", "height", "fps"]
    return all(key in config and config[key] is not None for key in required)


# ---- from capabilities_code_promoter.py ----


import hashlib
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class CodeAttestation:
    file_path: str
    hash: str
    timestamp: str
    signer: str
    environment: str
    semantic_uid: str
    signature: Optional[str] = None


@dataclass
class PromotionRequest:
    files: List[str]
    from_environment: str
    to_environment: str
    requester: str
    reason: str
    semantic_uids: List[str]


@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    attestations: List[CodeAttestation]


class CodePromoter:
    """
    Code Promoter (The Customs Officer).
    Validates code promotion between environments.
    """

    _instance = None
    _policies: Dict[str, Dict[str, Any]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CodePromoter, cls).__new__(cls)
            cls._instance._initialize_policies()
        return cls._instance

    def _initialize_policies(self):
        self._policies = {
            "dev_to_staging": {
                "allowed_environments": ["development", "test"],
                "require_approval": False,
                "min_approvals": 0,
                "signature_required": False,
                "semantic_uid_pattern": r"^[a-z]+:[a-z]+:v\d+(?:\.\d+)?$",
            },
            "staging_to_prod": {
                "allowed_environments": ["staging"],
                "require_approval": True,
                "min_approvals": 2,
                "signature_required": True,
                "semantic_uid_pattern": r"^[a-z]+:[a-z]+:v\d+\.\d+$",
            },
        }

    async def validate_promotion(self, request: PromotionRequest) -> ValidationResult:
        errors = []
        warnings = []
        attestations = []

        print(
            f"🔍 Validating promotion from {request.from_environment} to {request.to_environment}"
        )

        # 1. Environment Policy
        policy_key = f"{request.from_environment.replace('development', 'dev')}_to_{request.to_environment.replace('production', 'prod')}"
        policy = self._policies.get(policy_key)

        if not policy:
            # Fallback or strict fail
            if request.to_environment == "staging":
                policy = self._policies["dev_to_staging"]
            elif request.to_environment == "production":
                policy = self._policies["staging_to_prod"]
            else:
                errors.append(
                    f"No promotion policy found for {request.from_environment} -> {request.to_environment}"
                )
                return ValidationResult(False, errors, warnings, attestations)

        if request.from_environment not in policy["allowed_environments"]:
            errors.append(
                f"Environment {request.from_environment} is not allowed for this promotion path"
            )

        # 2. File Validation
        for file_path in request.files:
            try:
                attestation = await self._create_attestation(file_path, request)

                # Semantic UID Check
                if not re.match(
                    policy["semantic_uid_pattern"], attestation.semantic_uid
                ):
                    errors.append(
                        f"Invalid semantic UID format for {file_path}: {attestation.semantic_uid}"
                    )

                # Signature Requirement
                if policy["signature_required"] and not attestation.signature:
                    errors.append(
                        f"Signature required for {file_path} but not provided"
                    )

                attestations.append(attestation)
            except Exception as e:
                errors.append(f"Failed to attest {file_path}: {str(e)}")

        # 3. Approval Check
        if policy["require_approval"]:
            warnings.append("Manual approval required for this promotion")

        # 4. Success Check
        is_valid = len(errors) == 0

        if is_valid:
            print(f"✅ Promotion validation passed with {len(warnings)} warnings")
        else:
            print(f"❌ Promotion validation failed with {len(errors)} errors")

        return ValidationResult(is_valid, errors, warnings, attestations)

    async def _create_attestation(
        self, file_path: str, request: PromotionRequest
    ) -> CodeAttestation:
        # Check actual file existence in real usage
        # content = open(file_path, 'rb').read()
        # For demo, simulate hash
        content = f"content_of_{file_path}".encode()
        file_hash = hashlib.sha256(content).hexdigest()

        semantic_uid = (
            request.semantic_uids[0] if request.semantic_uids else "unknown:unknown:v1"
        )

        attestation = CodeAttestation(
            file_path=file_path,
            hash=file_hash,
            timestamp=datetime.now().isoformat(),
            signer=request.requester,
            environment=request.to_environment,
            semantic_uid=semantic_uid,
            signature=self._sign_attestation(file_hash, request.requester),
        )
        return attestation

    def _sign_attestation(self, data_hash: str, signer: str) -> str:
        # Simulate signing
        # In real world: use RSA private key
        payload = (
            f"{data_hash}:{signer}:{os.getenv('ATTESTATION_PRIVATE_KEY', 'dummy_key')}"
        )
        return hashlib.sha256(payload.encode()).hexdigest()


# Global Instance
promoter = CodePromoter()


# ---- from capabilities_task_processor.py ----


from typing import Optional, Dict, Any
from modules.system.src.infrastructure_structured_logger import Logger_Structured

logger = Logger_Structured(__name__)


def send_email_task(email: str, subject: str, content: str) -> Dict[str, Any]:
    """
    Task to send email - to be executed by RQ worker
    """
    try:
        logger.info(
            "Starting email task",
            extra={"email": email, "subject": subject, "task_type": "send_email"},
        )

        # Simulate email sending logic
        # In production, integrate with your email service (SendGrid, AWS SES, etc.)
        # import smtplib
        # from email.mime.text import MIMEText
        # from email.mime.multipart import MIMEMultipart

        # For now, just log and simulate success
        logger.info(
            "Email sent successfully",
            extra={"email": email, "subject": subject, "task_type": "send_email"},
        )

        return {
            "status": "success",
            "email": email,
            "subject": subject,
            "message": "Email sent successfully",
        }

    except Exception as e:
        logger.error(
            "Failed to send email",
            extra={
                "email": email,
                "subject": subject,
                "error": str(e),
                "error_type": type(e).__name__,
                "task_type": "send_email",
            },
            exc_info=True,
        )
        raise


def process_data_task(data: Dict[str, Any], processor_type: str) -> Dict[str, Any]:
    """Generic data processing task"""
    try:
        logger.info(
            "Starting data processing task",
            extra={
                "processor_type": processor_type,
                "data_keys": list(data.keys()),
                "task_type": "process_data",
            },
        )

        # Process data based on processor_type
        result = {
            "processed": True,
            "processor": processor_type,
            "original_size": len(str(data)),
        }

        logger.info(
            "Data processing task completed",
            extra={
                "processor_type": processor_type,
                "result": result,
                "task_type": "process_data",
            },
        )

        return result

    except Exception as e:
        logger.error(
            "Data processing task failed",
            extra={
                "processor_type": processor_type,
                "error": str(e),
                "task_type": "process_data",
            },
            exc_info=True,
        )
        raise


# ---- from capabilities_type_guards.py ----


from typing import Any

from modules.shared.src.common.contract_adapter_port import (
    AssetProviderPort,
    CachePort,
    CompositorPort,
    FileSystemPort,
    GpuRendererPort,
    LayerCompositorPort,
    SystemMonitorPort,
    UIRendererPort,
    VideoPort,
)
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.common.taxonomy_base_vo import DragState
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.compositor.contract_camera_viewport_port import ViewportLike
from src.core._02_capabilities._05_system.system_protocol import (
    AssetEntity,
    AssetLoaderPort,
    CompositorConfig,
    Direction,
    LayerType,
    MonitoringPort,
    PipelineStatistics,
    VisualDebuggerPort,
    WorkerPort,
)  # UNRESOLVED


def is_asset_entity(obj: Any) -> bool:
    """Check if obj is an AssetEntity instance."""
    return isinstance(obj, AssetEntity)


def is_asset_loader_port(obj: Any) -> bool:
    """Check if obj implements AssetLoaderPort."""
    return isinstance(obj, AssetLoaderPort)


def is_asset_provider_port(obj: Any) -> bool:
    """Check if obj implements AssetProviderPort."""
    return isinstance(obj, AssetProviderPort)


def is_cache_port(obj: Any) -> bool:
    """Check if obj implements CachePort."""
    return isinstance(obj, CachePort)


def is_compositor_config(obj: Any) -> bool:
    """Check if obj is a CompositorConfig instance."""
    return isinstance(obj, CompositorConfig)


def is_compositor_manifest(obj: Any) -> bool:
    """Check if obj is a CompositorManifest instance."""
    return isinstance(obj, CompositorManifest)


def is_compositor_port(obj: Any) -> bool:
    """Check if obj implements CompositorPort."""
    return isinstance(obj, CompositorPort)


def is_direction(obj: Any) -> bool:
    """Check if obj is a Direction instance."""
    return isinstance(obj, Direction)


def is_drag_state(obj: Any) -> bool:
    """Check if obj is a DragState instance."""
    return isinstance(obj, DragState)


def is_file_system_port(obj: Any) -> bool:
    """Check if obj implements FileSystemPort."""
    return isinstance(obj, FileSystemPort)


def is_gpu_renderer_port(obj: Any) -> bool:
    """Check if obj implements GpuRendererPort."""
    return isinstance(obj, GpuRendererPort)


def is_layer_compositor_port(obj: Any) -> bool:
    """Check if obj implements LayerCompositorPort."""
    return isinstance(obj, LayerCompositorPort)


def is_layer_type(obj: Any) -> bool:
    """Check if obj is a LayerType instance."""
    return isinstance(obj, LayerType)


def is_monitoring_port(obj: Any) -> bool:
    """Check if obj implements MonitoringPort."""
    return isinstance(obj, MonitoringPort)


def is_pipeline_statistics(obj: Any) -> bool:
    """Check if obj is a PipelineStatistics instance."""
    return isinstance(obj, PipelineStatistics)


def is_psd_input_port(obj: Any) -> bool:
    """Check if obj implements PsdInputPort."""
    return isinstance(obj, PsdInputPort)


def is_system_monitor_port(obj: Any) -> bool:
    """Check if obj implements SystemMonitorPort."""
    return isinstance(obj, SystemMonitorPort)


def is_ui_renderer_port(obj: Any) -> bool:
    """Check if obj implements UIRendererPort."""
    return isinstance(obj, UIRendererPort)


def is_video_port(obj: Any) -> bool:
    """Check if obj implements VideoPort."""
    return isinstance(obj, VideoPort)


def is_viewport_like(obj: Any) -> bool:
    """Check if obj implements ViewportLike."""
    return isinstance(obj, ViewportLike)


def is_visual_debugger_port(obj: Any) -> bool:
    """Check if obj implements VisualDebuggerPort."""
    return isinstance(obj, VisualDebuggerPort)


def is_worker_port(obj: Any) -> bool:
    """Check if obj implements WorkerPort."""
    return isinstance(obj, WorkerPort)


# Aggregated port type guard catalog for batch validation
PORT_TYPE_GUARDS = {
    "asset_loader": is_asset_loader_port,
    "asset_provider": is_asset_provider_port,
    "cache": is_cache_port,
    "compositor": is_compositor_port,
    "file_system": is_file_system_port,
    "gpu_renderer": is_gpu_renderer_port,
    "layer_compositor": is_layer_compositor_port,
    "monitoring": is_monitoring_port,
    "psd_input": is_psd_input_port,
    "system_monitor": is_system_monitor_port,
    "ui_renderer": is_ui_renderer_port,
    "video": is_video_port,
    "viewport": is_viewport_like,
    "visual_debugger": is_visual_debugger_port,
    "worker": is_worker_port,
}


def validate_port(name: str, obj: Any) -> bool:
    """Validate a port object against its expected type."""
    guard = PORT_TYPE_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)


# ---- from capabilities_media_output_service.py ----


from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import MethodType, SimpleNamespace

from modules.system.src.contract_system_protocol import PROJECT_ID_DIGITS, PROJECT_ID_PARTS_MIN, MediaOutputConfig, MediaOutputPath
from modules.system.src.infrastructure_io_service import read_json as read_json_io
from modules.system.src.infrastructure_io_service import write_json as write_json_io
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import ProjectManifest


def _MediaOutputService____init__(self, config: MediaOutputConfig | None = None):
    """
    Initialize media output service.

    Args:
        config: Media output configuration (uses defaults if None)
    """
    self._config = config or MediaOutputConfig()


def _MediaOutputService__config(self) -> MediaOutputConfig:
    return self._config


def _MediaOutputService__create_project(
    self, project_id: str | None = None
) -> MediaOutputPath:
    """
    Create a new project with folder structure.

    Args:
        project_id: Optional custom ID.
                   - None or "." means session IS project (no subfolder)
                   - String means create subfolder with that name
                   - "auto" means generate sequential ID

    Returns:
        MediaOutputPath for the new project
    """
    if project_id is None:
        project_id = "."
    elif project_id == "auto":
        project_id = self._generate_auto_project_id(self._config.base_path)
    output_path = MediaOutputPath(
        base_path=self._config.base_path, project_id=project_id
    )
    # Replaced output_path.ensure_structure()
    output_path.project_root.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    manifest = ProjectManifest(
        project_id=project_id,
        created_at=now,
        updated_at=now,
        metadata={
            "fps": self._config.fps,
            "width": self._config.final_width,
            "height": self._config.final_height,
        },
    )
    self._save_manifest(output_path, manifest)
    return output_path


def _MediaOutputService__ensure_scenario_structure(
    self, output_path: MediaOutputPath
) -> None:
    """
    Ensure all hardcoded scenario subfolders exist within the project.
    This enforces the exclusive structure requirement.
    """
    project_root = output_path.project_root
    for folder_name in self.SCENARIO_FOLDERS:
        scenario_path = project_root / folder_name
        scenario_path.mkdir(parents=True, exist_ok=True)


def _MediaOutputService__get_project(self, project_id: str) -> MediaOutputPath:
    """Get MediaOutputPath for existing project."""
    return MediaOutputPath(base_path=self._config.base_path, project_id=project_id)


def _MediaOutputService__ensure_layer(
    self, output_path: MediaOutputPath, layer_name: str
) -> Path:
    """
    Ensure a layer folder exists within the project and update the manifest.

    Args:
        output_path: The MediaOutputPath for the current project.
        layer_name: The name of the layer to ensure.

    Returns:
        The Path to the frames directory for the specified layer.
    """
    # Replaced output_path.ensure_layer_structure(layer_name)
    output_path.calculate_animation_frames_dir(layer_name).mkdir(
        parents=True, exist_ok=True
    )
    manifest = self._load_manifest(output_path)
    if manifest and layer_name not in manifest.layers:
        new_layers = list(manifest.layers)
        new_layers.append(layer_name)
        updated_manifest = replace(
            manifest, layers=new_layers, updated_at=datetime.now()
        )
        self._save_manifest(output_path, updated_manifest)
    return output_path.get_layer_frames_dir(layer_name)


def _MediaOutputService__update_manifest_status(
    self, output_path: MediaOutputPath, status: str
) -> None:
    """Update project status in manifest."""
    manifest = self._load_manifest(output_path)
    if manifest:
        updated_manifest = replace(manifest, status=status, updated_at=datetime.now())
        self._save_manifest(output_path, updated_manifest)


def _MediaOutputService___generate_auto_project_id(base_path: Path) -> str:
    """
    Generate sequential project ID (e.g. 00001_HH:MM-DD-MM-YYYY).
    Scans base_path for pattern NNNNN_*
    """
    if not base_path.exists():
        return f"00001_{datetime.now().strftime('%H:%M-%d-%m-%Y')}"
    existing_dirs = [d for d in base_path.iterdir() if d.is_dir()]
    max_id = 0
    for path in existing_dirs:
        dirname = path.name
        try:
            parts = dirname.split("_")
            if (
                len(parts) >= PROJECT_ID_PARTS_MIN
                and parts[0].isdigit()
                and (len(parts[0]) == PROJECT_ID_DIGITS)
            ):
                current_id = int(parts[0])
                max_id = max(max_id, current_id)
        except ValueError:
            continue
    next_id = max_id + 1
    timestamp = datetime.now().strftime("%H:%M-%d-%m-%Y")
    return f"{next_id:0{PROJECT_ID_DIGITS}d}_{timestamp}"


def _MediaOutputService___save_manifest(
    self, output_path: MediaOutputPath, manifest: ProjectManifest
) -> None:
    """Save manifest JSON to project root."""
    manifest_path = output_path.manifest_path
    write_json_io(str(manifest_path), manifest.to_dict())


def _MediaOutputService___load_manifest(
    self, output_path: MediaOutputPath
) -> ProjectManifest | None:
    """Load manifest JSON from project root, returns None if missing."""
    manifest_path = output_path.manifest_path
    if not manifest_path.exists():
        return None
    data = read_json_io(str(manifest_path))
    return ProjectManifest.from_dict(data)


def _MediaOutputService__organize_output_files(
    self, output_path: MediaOutputPath
) -> None:
    """
    Organize files in the project root AND subfolders if they exceed threshold.
    Recursive (depth=1) to handle layer folders.
    Structure Rules:
    - allowed file extensions: .json, .png, .mp4
    - invalid extensions are removed
    - > 10 PNGs -> png_sequence/
    - > 10 MP4s -> mp4_sequence/
    """
    root = output_path.project_root
    if not root.exists():
        return
    self._organize_directory(root)
    for item in root.iterdir():
        if item.is_dir() and (not item.name.endswith("_sequence")):
            self._organize_directory(item)


def _MediaOutputService___organize_directory(self, directory: Path) -> None:
    """Internal helper to organize a single directory."""
    threshold = 10
    allowed_suffixes = {".json", ".png", ".mp4"}
    param_map = {".png": "png_sequence", ".mp4": "mp4_sequence"}
    files_by_ext = {ext: [] for ext in param_map}

    removed = 0
    for file_path in directory.iterdir():
        if not file_path.is_file():
            continue

        suffix = file_path.suffix.lower()
        if suffix not in allowed_suffixes:
            try:
                file_path.unlink()
                removed += 1
            except OSError as e:
                print(f"  Warning: Could not remove invalid file {file_path.name}: {e}")
            continue

        if suffix in param_map:
            files_by_ext[suffix].append(file_path)

    if removed:
        print(f"[Cleanup] Removed {removed} invalid file(s) from {directory.name}/")

    for ext, files in files_by_ext.items():
        if len(files) > threshold:
            target_folder = directory / param_map[ext]
            target_folder.mkdir(exist_ok=True)
            print(
                f"[Cleanup] Moving {len(files)} {ext} files to {directory.name}/{target_folder.name}/"
            )
            for f in files:
                try:
                    f.rename(target_folder / f.name)
                except OSError as e:
                    print(f"  Warning: Could not move {f.name}: {e}")


def MediaOutputService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `MediaOutputService`."""
    _obj = SimpleNamespace(_capability_name="MediaOutputService")
    _obj.SCENARIO_FOLDERS = [
        "s01_path_resolution",
        "s02_easing_math",
        "s03_layout_basic_mapping",
        "s04_layout_visibility",
        "s05_layout_psd_scenarios",
        "s06_timeline_planning",
        "s07_layer_render",
        "s08_compositing",
        "s09_core_pipeline",
        "s10_brush_easing",
        "s11_brush_multi",
        "s12_overlay",
        "s13_smart_director",
        "s14_director_integration",
        "s15_final_pipeline",
        "s16_drag_and_drop",
        "s17_benchmark",
    ]
    setattr(
        _obj, "create_project", MethodType(_MediaOutputService__create_project, _obj)
    )
    setattr(
        _obj,
        "ensure_scenario_structure",
        MethodType(_MediaOutputService__ensure_scenario_structure, _obj),
    )
    setattr(_obj, "get_project", MethodType(_MediaOutputService__get_project, _obj))
    setattr(_obj, "ensure_layer", MethodType(_MediaOutputService__ensure_layer, _obj))
    setattr(
        _obj,
        "update_manifest_status",
        MethodType(_MediaOutputService__update_manifest_status, _obj),
    )
    setattr(
        _obj,
        "_generate_auto_project_id",
        _MediaOutputService___generate_auto_project_id,
    )
    setattr(
        _obj, "_save_manifest", MethodType(_MediaOutputService___save_manifest, _obj)
    )
    setattr(
        _obj, "_load_manifest", MethodType(_MediaOutputService___load_manifest, _obj)
    )
    setattr(
        _obj,
        "organize_output_files",
        MethodType(_MediaOutputService__organize_output_files, _obj),
    )
    setattr(
        _obj,
        "_organize_directory",
        MethodType(_MediaOutputService___organize_directory, _obj),
    )
    _MediaOutputService____init__(_obj, *args, **kwargs)
    setattr(_obj, "config", _MediaOutputService__config(_obj))
    return _obj
