"""
Module: protocols.py

Tujuan:
    Definisi protokol internal untuk modul komunikasi.

Masalah:
    Dibutuhkan kontrak internal yang konsisten untuk berbagai provider email tanpa harus bergantung pada kontrak Core secara langsung di setiap file.

Solusi:
    Menyediakan interface IEmailPort yang digunakan oleh SendGridAdapter dan service resilient lainnya.
"""

from typing import Protocol


class IEmailPort(Protocol):
    async def send_email(self, to: str, subject: str, body: str) -> bool: ...
