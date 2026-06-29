"""
Module: providers/protocols.py

Tujuan:
    Definisi interface IStorageProvider.

Masalah:
    Berbagai tipe penyimpanan (Lokal, S3, MinIO) harus dapat digunakan secara transparan oleh layer aplikasi tanpa mengetahui detail teknisnya.

Solusi:
    Mendefinisikan metode standar (upload, download, exists, delete, get_url) yang wajib diimplementasikan oleh setiap provider storage.
"""
from typing import Protocol, Optional


class BrushToolFactoryProtocol: pass
class CanvasStateProtocol: pass
class ImageProcessorProtocol: pass


class IStorageProvider(Protocol):
    """Interface for storage providers."""
    
    def upload(self, source_path: str, destination_path: str) -> bool:
        """Upload a file from source_path to destination_path."""
        ...
    
    def download(self, source_path: str, destination_path: str) -> bool:
        """Download a file from source_path to destination_path."""
        ...
    
    def exists(self, path: str) -> bool:
        """Check if a file exists at the given path."""
        ...
    
    def delete(self, path: str) -> bool:
        """Delete a file at the given path."""
        ...
    
    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Get a URL for the file (presigned for S3, local path for local)."""
        ...
