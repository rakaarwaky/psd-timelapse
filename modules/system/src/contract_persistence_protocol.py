"""
Module: persistence_protocol.py

Tujuan:
    Facade internal (Menteri Dalam Negeri) untuk komunikasi dengan Core Taxonomy.

Masalah:
    Menghindari sirkular dependency antara Persistence dan Core dengan menyediakan titik akses terpusat.

Solusi:
    Implementasi protocol/facade yang mengimpor entitas dari Core dan menyediakannya untuk modul internal persistence.
"""

from src.infrastructure._02_persistence._03_orm.models.base import Base

__all__ = [
    "Base",
]
