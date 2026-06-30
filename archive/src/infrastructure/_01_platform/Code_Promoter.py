"""
Module: Code_Promoter.py

Tujuan:
    Validasi integritas kode dan registrasi komponen (The Customs Officer).

Masalah:
    Memastikan hanya komponen dengan format UID yang benar dan sintaks valid yang diizinkan berjalan.

Solusi:
    Implementasi CodePromoter dengan fitur validasi UID, checksum, dan verifikasi signature.
"""

import ast
import hashlib
import inspect
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

try:
    from src.infrastructure._01_platform._01_config import Config_Loader

    config = Config_Loader.config
except ImportError:
    config = None
    print("Warning: Config module not found")

try:
    from src.infrastructure._01_platform._02_observability.Logger_Structured import (
        Logger_Structured,
    )

    logger = Logger_Structured("codepromoter")
except ImportError:
    import logging

    logger = logging.getLogger(__name__)
    print("Warning: Structured logger not found, using basic logging")


class CodePromoter:
    """
    Code Promoter (The Customs Officer).
    Validates code integrity, UIDs, and structure before allowing execution.
    Singleton pattern ensures single point of validation.
    """

    _instance = None
    _registry: Dict[str, Any] = {}
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CodePromoter, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._initialized = True
            if config:
                self.validation_enabled = config.get(
                    "integrity.validation_enabled", True
                )
            else:
                self.validation_enabled = True
            logger.info(
                "CodePromoter initialized",
                extra={"validation_enabled": self.validation_enabled},
            )

    def validate_uid(self, uid: str) -> bool:
        """
        Validates if a UID string follows the specific format:
        e.g., 'domain.module.component.element'
        """
        if not self.validation_enabled:
            return True

        # Enhanced regex for dot-separated lowercase words with numbers and underscores
        pattern = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$"
        if not re.match(pattern, uid):
            logger.error("Invalid UID format", extra={"uid": uid, "pattern": pattern})
            return False

        # Ensure minimum depth of 3 parts: domain.module.component
        parts = uid.split(".")
        if len(parts) < 3:
            logger.error(
                "UID must have at least 3 parts (domain.module.component)",
                extra={"uid": uid, "parts_count": len(parts)},
            )
            return False

        return True

    def calculate_checksum(self, code_content: str) -> str:
        """Calculates SHA256 checksum of code content"""
        return hashlib.sha256(code_content.encode("utf-8")).hexdigest()

    def validate_syntax(self, file_path: Path) -> bool:
        """Validates that a Python file has valid syntax"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                ast.parse(f.read())
            return True
        except SyntaxError as e:
            logger.error(
                "Syntax validation failed",
                extra={
                    "file_path": str(file_path),
                    "error": str(e),
                    "line": e.lineno if hasattr(e, "lineno") else None,
                },
            )
            return False
        except Exception as e:
            logger.error(
                "Failed to read/parse file",
                extra={"file_path": str(file_path), "error": str(e)},
            )
            return False

    def validate_files_in_directory(self, directory_path: str) -> Dict[str, List[str]]:
        """
        Recursively validates all Python files in a directory.
        Returns dictionary with valid and invalid files.
        """
        if not self.validation_enabled:
            return {"valid": [], "invalid": []}

        directory = Path(directory_path)
        if not directory.exists():
            logger.error(
                "Directory does not exist", extra={"directory": directory_path}
            )
            return {"valid": [], "invalid": []}

        valid_files = []
        invalid_files = []

        # Walk through all files recursively
        for file_path in directory.rglob("*.py"):
            # Skip hidden files and __pycache__
            if any(
                part.startswith(".") or part == "__pycache__"
                for part in file_path.parts
            ):
                continue

            relative_path = file_path.relative_to(directory)

            if self.validate_syntax(file_path):
                valid_files.append(str(relative_path))
                logger.debug(
                    "File validation passed", extra={"file_path": str(relative_path)}
                )
            else:
                invalid_files.append(str(relative_path))

        logger.info(
            "Directory validation completed",
            extra={
                "directory": directory_path,
                "valid_count": len(valid_files),
                "invalid_count": len(invalid_files),
                "invalid_files": invalid_files if invalid_files else None,
            },
        )

        return {"valid": valid_files, "invalid": invalid_files}

    def register(self, uid: str, component: Any, checksum: Optional[str] = None):
        """
        Registers a component if it passes validation.
        """
        if not self.validate_uid(uid):
            raise ValueError(f"Invalid UID: {uid}")

        # Optional checksum verification
        if checksum:
            # This is a placeholder for actual checksum verification
            # In production, you'd get the source code of the component
            pass

        if uid in self._registry:
            logger.warning("UID already registered, overwriting", extra={"uid": uid})

        self._registry[uid] = {
            "component": component,
            "checksum": checksum,
            "registered_at": "2024-01-01",  # Replace with actual timestamp
        }

        logger.info(
            "Component registered successfully",
            extra={"uid": uid, "type": type(component).__name__},
        )

    def get(self, uid: str) -> Any:
        """Retrieve registered component by UID"""
        entry = self._registry.get(uid)
        if entry:
            return entry["component"]
        logger.warning("Component not found", extra={"uid": uid})
        return None

    def get_all_registered(self) -> List[str]:
        """Get list of all registered UIDs"""
        return list(self._registry.keys())

    def verify_function_signature(
        self, func: Callable, expected_args: List[str]
    ) -> bool:
        """
        Validates that a function has the expected arguments.
        """
        sig = inspect.signature(func)
        params = list(sig.parameters.keys())

        # Handle self/cls for methods
        if params and params[0] in ["self", "cls"]:
            params = params[1:]

        if params != expected_args:
            logger.error(
                "Function signature mismatch",
                extra={
                    "function": func.__name__,
                    "expected": expected_args,
                    "actual": params,
                },
            )
            return False

        logger.debug(
            "Function signature verified",
            extra={"function": func.__name__, "params": params},
        )
        return True

    def clear_registry(self):
        """Clear all registered components (mainly for testing)"""
        self._registry.clear()
        logger.info("Registry cleared")


# Global Singleton Instance
promoter = CodePromoter()
