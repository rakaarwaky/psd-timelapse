"""
Module: Promoter_Code.py

Tujuan:
    Validasi promosi kode antar environment (Dev/Staging/Prod).

Masalah:
    Perlunya kontrol ketat saat memindahkan kode ke lingkungan produksi untuk menjaga stabilitas sistem.

Solusi:
    Implementasi logic promosi berdasarkan policy environment, atestasi, dan tanda tangan digital.
"""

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
