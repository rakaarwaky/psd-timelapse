"""
Module: platform_protocol.py

Tujuan:
    Facade internal (Menteri Dalam Negeri) untuk registrasi contract Taxonomy.

Masalah:
    Memisahkan definisi kontrak di Core dengan implementasi teknis di Platform (Hexagonal Architecture).

Solusi:
    Mengekspor interface port agar dapat diimplementasikan oleh adapter di layer platform.
"""

from modules.shared.src.common.contract_adapter_port import SystemMonitorPort
from modules.shared.src.common.contract_adapter_port import LoggerPort
from modules.shared.src.common.contract_adapter_port import TimePort

__all__ = [
    "SystemMonitorPort",
    "LoggerPort",
    "TimePort",
]
