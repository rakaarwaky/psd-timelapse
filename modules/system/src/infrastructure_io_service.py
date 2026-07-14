"""
Module: io_service.py

Tujuan:
    File paths + data → Read/write operations through port abstraction

Masalah:
    File I/O must go through FileSystemPort for testability and platform independence

Solusi:
    Service wrapping FileSystemPort with typed read/write operations for PSD, JSON, and binary data
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from modules.shared.src.common.contract_adapter_port import FileSystemPort
from modules.system.src.contract_system_protocol import ResultBox

# This module provides the concrete IO implementation
# that satisfies the FileSystemPort contract.
_PROTOCOL_CONTRACT: type = FileSystemPort
_RESULT_TYPE: type = ResultBox

# ============================================================
# Path Operations
# ============================================================


def resolve_path(
    path: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
    ensure_exists: bool = False,
) -> Path:
    """
    Resolve a path relative to base_path.
    """
    base = Path(base_path) if base_path else Path.cwd()
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = base / resolved

    resolved = resolved.resolve()

    if ensure_exists and not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {resolved}")

    return resolved


def ensure_directory(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> Path:
    """
    Ensure a directory exists, creating it if necessary.
    """
    dir_path = resolve_path(path, base_path=base_path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


# ============================================================
# File Operations
# ============================================================


def read_text(
    path: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
    encoding: str = "utf-8",
) -> str:
    """
    Read text file content.
    """
    file_path = resolve_path(path, base_path=base_path, ensure_exists=True)
    return file_path.read_text(encoding=encoding)


def write_text(
    path: Union[str, Path],
    content: str,
    base_path: Optional[Union[str, Path]] = None,
    encoding: str = "utf-8",
) -> Path:
    """
    Write text content to file.
    """
    file_path = resolve_path(path, base_path=base_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding=encoding)
    return file_path


def read_json(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> Dict[str, Any]:
    """
    Read JSON file.
    """
    content = read_text(path, base_path=base_path)
    return json.loads(content)


def write_json(
    path: Union[str, Path],
    data: Dict[str, Any],
    base_path: Optional[Union[str, Path]] = None,
    indent: int = 2,
) -> Path:
    """
    Write data to JSON file.
    """
    content = json.dumps(data, indent=indent, default=str)
    return write_text(path, content, base_path=base_path)


def read_bytes(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> bytes:
    """
    Read binary file content.
    """
    file_path = resolve_path(path, base_path=base_path, ensure_exists=True)
    return file_path.read_bytes()


def write_bytes(
    path: Union[str, Path], data: bytes, base_path: Optional[Union[str, Path]] = None
) -> Path:
    """
    Write binary content to file.
    """
    file_path = resolve_path(path, base_path=base_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(data)
    return file_path


# ============================================================
# Directory Operations
# ============================================================


def list_files(
    path: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
    pattern: str = "*",
    recursive: bool = False,
) -> List[Path]:
    """
    List files in directory.
    """
    dir_path = resolve_path(path, base_path=base_path, ensure_exists=True)

    if recursive:
        return list(dir_path.rglob(pattern))
    else:
        return [p for p in dir_path.glob(pattern) if p.is_file()]


def list_directories(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> List[Path]:
    """
    List subdirectories.
    """
    dir_path = resolve_path(path, base_path=base_path, ensure_exists=True)
    return [p for p in dir_path.iterdir() if p.is_dir()]


def copy_file(
    src: Union[str, Path],
    dst: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
) -> Path:
    """
    Copy file to destination.
    """
    src_path = resolve_path(src, base_path=base_path, ensure_exists=True)
    dst_path = resolve_path(dst, base_path=base_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    return Path(shutil.copy2(src_path, dst_path))


def copy_directory(
    src: Union[str, Path],
    dst: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
) -> Path:
    """
    Copy directory recursively.
    """
    src_path = resolve_path(src, base_path=base_path, ensure_exists=True)
    dst_path = resolve_path(dst, base_path=base_path)
    return Path(shutil.copytree(src_path, dst_path))


def delete_file(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> None:
    """
    Delete a file.
    """
    file_path = resolve_path(path, base_path=base_path)
    if file_path.exists():
        file_path.unlink()


def delete_directory(
    path: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
    recursive: bool = False,
) -> None:
    """
    Delete a directory.
    """
    dir_path = resolve_path(path, base_path=base_path)
    if dir_path.exists():
        if recursive:
            shutil.rmtree(dir_path)
        else:
            dir_path.rmdir()


# ============================================================
# Utility Methods
# ============================================================


def file_exists(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> bool:
    """Check if file exists."""
    return resolve_path(path, base_path=base_path).is_file()


def directory_exists(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> bool:
    """Check if directory exists."""
    return resolve_path(path, base_path=base_path).is_dir()


def get_file_size(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> int:
    """Get file size in bytes."""
    file_path = resolve_path(path, base_path=base_path, ensure_exists=True)
    return file_path.stat().st_size


def get_file_info(
    path: Union[str, Path], base_path: Optional[Union[str, Path]] = None
) -> Dict[str, Any]:
    """
    Get comprehensive file information.
    """
    file_path = resolve_path(path, base_path=base_path, ensure_exists=True)
    stat = file_path.stat()

    return {
        "path": str(file_path),
        "name": file_path.name,
        "stem": file_path.stem,
        "suffix": file_path.suffix,
        "size_bytes": stat.st_size,
        "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "is_file": file_path.is_file(),
        "is_directory": file_path.is_dir(),
    }


def cleanup_temp_files(
    directory: Union[str, Path],
    base_path: Optional[Union[str, Path]] = None,
    pattern: str = "*.tmp",
    max_age_seconds: Optional[int] = None,
) -> int:
    """
    Clean up temporary files.
    """
    dir_path = resolve_path(directory, base_path=base_path)
    if not dir_path.exists():
        return 0

    deleted_count = 0
    now = datetime.now().timestamp()

    for file_path in dir_path.glob(pattern):
        if file_path.is_file():
            if max_age_seconds is None:
                file_path.unlink()
                deleted_count += 1
            else:
                age = now - file_path.stat().st_mtime
                if age > max_age_seconds:
                    file_path.unlink()
                    deleted_count += 1

    return deleted_count
