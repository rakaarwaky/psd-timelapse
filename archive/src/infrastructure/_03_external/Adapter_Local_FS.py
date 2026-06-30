"""
Module: Adapter_Local_FS.py

Tujuan:
    Implementasi FileSystemPort menggunakan sistem file lokal standar.

Masalah:
    Dibutuhkan abstraksi untuk operasi I/O file dasar agar logika domain tidak terikat langsung pada modul 'os' atau 'shutil'.

Solusi:
    AdapterLocalFS menyediakan wrapper untuk pembacaan/penulisan byte dan teks, manajemen direktori, serta pembuatan symlink dengan fallback.
"""

import os
import shutil

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    FileSystemPort,
)


class AdapterLocalFS(FileSystemPort, AdapterMixin):
    """Standard local file system implementation."""

    def read_bytes(self, path: str) -> bytes:
        with open(path, "rb") as f:
            return f.read()

    def write_bytes(self, path: str, data: bytes) -> None:
        with open(path, "wb") as f:
            f.write(data)

    def read_text(self, path: str, encoding: str = "utf-8") -> str:
        with open(path, encoding=encoding) as f:
            return f.read()

    def write_text(self, path: str, content: str, encoding: str = "utf-8") -> None:
        with open(path, "w", encoding=encoding) as f:
            f.write(content)

    def exists(self, path: str) -> bool:
        return os.path.exists(path)

    def delete(self, path: str) -> None:
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)

    def list_directory(self, path: str) -> list[str]:
        return os.listdir(path)

    def create_directory(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def join_path(self, *parts: str) -> str:
        return os.path.join(*parts)

    def create_symlink(
        self, source: str, destination: str, fallback_copy: bool = True
    ) -> None:
        if os.path.exists(destination):
            os.remove(destination)
        try:
            os.symlink(source, destination)
        except OSError:
            if fallback_copy:
                shutil.copy2(source, destination)
            else:
                raise

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Local File System Adapter",
            version="1.0.0",
            library_name="os/shutil",
            library_version="Standard Library",
            capabilities=("disk_io", "directory_management", "symlinks"),
        )

    def health_check(self) -> bool:
        """OS operations are always available on the host."""
        return True
