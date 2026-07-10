# PURPOSE: Registry of external adapters injected by bootstrap

from dataclasses import dataclass
from typing import Optional

from .taxonomy_common_vo import FilePath
from .contract_adapter_port import (
    PsdReaderPort,
    VideoPort,
    LoggerPort,
    NotificationPort,
    TimePort,
    FileSystemPort,
)
from ..rendering.contract_rendering_adapter_ports import (
    ImageLibraryPort,
    ArrayMathPort,
    ExrExportPort,
    GpuRendererPort,
)
from ..system.contract_system_adapter_ports import SystemMonitorPort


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
