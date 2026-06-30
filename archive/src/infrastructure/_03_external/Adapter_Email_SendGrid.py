"""
Module: Adapter_Email_SendGrid.py

Tujuan:
    Implementasi email port menggunakan layanan SendGrid.

Masalah:
    Pengiriman email notifikasi status render secara cloud-native.

Solusi:
    SendGridAdapter menyediakan integrasi dengan API SendGrid (untuk saat ini disimulasikan) dengan dukungan async.
"""

import asyncio
import logging

from .protocols import IEmailPort

logger = logging.getLogger(__name__)


class SendGridAdapter(IEmailPort):
    """Concrete adapter for SendGrid."""

    async def send_email(self, to: str, subject: str, body: str) -> bool:
        logger.info(f"📧 [SendGrid] Sending email to {to}: {subject}")
        # Simulate API latency
        await asyncio.sleep(0.1)
        return True
