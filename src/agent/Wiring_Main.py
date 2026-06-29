"""
Module: src/bootstrap/_01_development/_01_wiring/Wiring_Main.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""
from typing import Optional

from src.bootstrap._00_foundation.container import Container
from src.bootstrap._00_foundation.infra_initializer import InfrastructureContainer

# Ports
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import RandomPort
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import LoggerPort
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import FileSystemPort

# Adapters (or Mocks)
from src.bootstrap._01_development._04_mocks.Mock_Time import SystemTimeAdapter
from src.bootstrap._01_development._04_mocks.Mock_Random import SystemRandomAdapter

def wire_development_container(
    infra: InfrastructureContainer,
    container: Optional[Container] = None
) -> Container:
    """
    Wire up the DI container with development-specific implementations.
    """
    if container is None:
        container = Container()

    # 1. Wire Infrastructure (Already initialized)
    # Register core infrastructure ports
    # Note: Assuming infra.logger implicitly satisfies LoggerPort or is compatible
    # container.register_singleton(LoggerPort, infra.logger) 
    
    # container.register_singleton(FileSystemPort, infra.storage)

    # 2. Wire Mocks/Stubs for "Missing" Ports (Time, Random)
    container.register_singleton(TimePort, SystemTimeAdapter())
    container.register_singleton(RandomPort, SystemRandomAdapter())
    
    return container
