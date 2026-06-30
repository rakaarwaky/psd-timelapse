"""
Module: adapter_registry.py

Adapter Contracts & Registry
----------------------------
Defines the registry of external adapters required by the Core domain.
Bootstrap is responsible for injecting concrete implementations into this registry.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_adapters/adapter_registry` sebagai bagian taxonomy pada area `_05_contracts/_03_adapters`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_adapters/adapter_registry` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_adapters`.

Solusi:
    Mendefinisikan `ExternalAdapters` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_adapters/adapter_registry.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from dataclasses import dataclass
from typing import Optional

from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_library_port import (
    ImageLibraryPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.math.array_math_port import (
    ArrayMathPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdReaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import VideoPort
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import LoggerPort
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    NotificationPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import (
    FileSystemPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.exr_export_port import (
    ExrExportPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.system_monitor_port import (
    SystemMonitorPort,
)


@dataclass
class ExternalAdapters:
    """
    Registry of required external adapters.
    Populated by Bootstrap via Infrastructure.
    """

    image_lib: ImageLibraryPort
    array_math: ArrayMathPort
    psd_reader: PsdReaderPort

    # Extended Capabilities
    video_port: Optional[VideoPort] = None
    gpu_renderer: Optional[GpuRendererPort] = None
    logger: Optional[LoggerPort] = None
    notifier: Optional[NotificationPort] = None
    time_port: Optional[TimePort] = None
    file_system: Optional[FileSystemPort] = None
    exr_export: Optional[ExrExportPort] = None
    system_monitor: Optional[SystemMonitorPort] = None

    def validate(self) -> None:
        """Ensure all required adapters are present."""
        if not self.image_lib:
            raise ValueError("ExternalAdapters: Missing image_lib implementation")
        if not self.array_math:
            raise ValueError("ExternalAdapters: Missing array_math implementation")
        if not self.psd_reader:
            raise ValueError("ExternalAdapters: Missing psd_reader implementation")

        # Optional validation for typically required services
        # if not self.logger:
        #     raise ValueError("ExternalAdapters: Missing logger implementation")
