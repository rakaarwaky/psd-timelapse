"""
Module: Adapter_RichConsole.py

Tujuan:
    Implementasi MonitoringPort menggunakan library 'rich' untuk output terminal yang interaktif.

Masalah:
    Dibutuhkan cara untuk menampilkan log, progress bar, dan tabel metrik secara visual di terminal selama proses render berlangsung.

Solusi:
    AdapterRichConsole menyediakan integrasi dengan Console rich, mendukung logging berwarna, pelaporan progress per job, dan tampilan tabel telemetry.
"""

import logging
import threading
import time
from typing import Dict, Optional

from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    LogLevel,
    MonitoringPort,
)


class AdapterRichConsole(MonitoringPort, AdapterMixin):
    """
    Adapter that outputs monitoring data to a rich console.
    Implements MonitoringPort.
    """

    def __init__(self, log_level: str = "INFO"):
        """
        Initialize the adapter.

        Args:
            log_level: Logging level
        """
        self.console = Console()
        self._setup_logging(log_level)
        self.active_progress = {}
        self.live_display = None
        self.lock = threading.RLock()

    def _setup_logging(self, level_name: str):
        """Configure rich logging."""
        level = getattr(logging, level_name.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format="%(message)s",
            datefmt="[%X]",
            handlers=[RichHandler(console=self.console, rich_tracebacks=True)],
        )
        self.logger = logging.getLogger("psd_timelapse")

    def log(
        self, level: LogLevel, message: str, context: Optional[Dict] = None
    ) -> None:
        """
        Log a message.

        Args:
            level: Log severity
            message: Message text
            context: Context data
        """
        msg = message
        if context:
            msg = f"{message} | {context}"

        if level == LogLevel.DEBUG:
            self.logger.debug(msg)
        elif level == LogLevel.INFO:
            self.logger.info(msg)
        elif level == LogLevel.WARNING:
            self.logger.warning(msg)
        elif level == LogLevel.ERROR:
            self.logger.error(msg)
        elif level == LogLevel.CRITICAL:
            self.logger.critical(msg)

    def report_progress(
        self,
        job_id: str,
        progress: float,
        current_operation: str,
        eta_seconds: Optional[float] = None,
    ) -> None:
        """
        Report progress update effectively using console.
        Note: Full progress bar management usually requires a context manager,
        so this is a simplified view for stat updates.
        """
        # A full implementation would manage a Progress() instance globally or per job.
        # Here we just log significant updates to keep it stateless/simple for the port contract.
        # Or, we can print a transient status.

        status_msg = f"[{job_id}] {current_operation} ({progress:.1f}%)"
        if eta_seconds:
            status_msg += f" ETA: {eta_seconds:.1f}s"

        # Only log significant increments or important states to avoid spam
        if progress % 10 < 0.1 or progress >= 99.9:
            self.logger.info(status_msg)

    def report_telemetry(self, telemetry: Dict) -> None:
        """
        Display telemetry stats.
        Note: Simplified - TelemetryBatchDTO not available.
        """
        # Create a table for telemetry
        table = Table(title="Telemetry")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        table.add_column("Unit", style="green")

        # Simplified telemetry handling without DTO
        if isinstance(telemetry, dict):
            for key, value in telemetry.items():
                table.add_row(str(key), str(value), "-")

        self.console.print(table)

    def start_span(self, operation_name: str) -> str:
        """Start a trace span."""
        span_id = f"span_{int(time.time() * 1000)}"
        self.logger.debug(f"Starting span: {operation_name} ({span_id})")
        return span_id

    def end_span(
        self, span_id: str, success: bool = True, error_message: Optional[str] = None
    ) -> None:
        """End a trace span."""
        status = "Success" if success else f"Failed: {error_message}"
        self.logger.debug(f"Ended span: {span_id} - {status}")

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Rich Console Monitor",
            version="1.0.0",
            library_name="rich",
            library_version="N/A",
            capabilities=(
                "logging",
                "telemetry",
                "progress_tracking",
                "tables",
                "trace_spans",
            ),
        )

    def health_check(self) -> bool:
        """Check if rich library is available."""
        try:
            import rich

            return True
        except ImportError:
            return False
