"""
Module: platform_protocol.py

Tujuan:
    Facade internal (Menteri Dalam Negeri) untuk registrasi contract Taxonomy.

Masalah:
    Memisahkan definisi kontrak di Core dengan implementasi teknis di Platform (Hexagonal Architecture).

Solusi:
    Mengekspor interface port agar dapat diimplementasikan oleh adapter di layer platform.
"""

from src.core._01_taxonomy._05_contracts._01_ports.system.system_monitor_port import (
    SystemMonitorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import LoggerPort
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort

__all__ = [
    "SystemMonitorPort",
    "LoggerPort",
    "TimePort",
]
