"""Infrastructure adapter for logging and system monitoring."""

import time
from typing import Callable, Optional

import psutil

from modules.shared.src.system.contract_logging_adapter_protocol import LoggingMonitorPort
from modules.shared.src.common.taxonomy_common_vo import MessageVO, ToggleVO
from modules.shared.src.common.taxonomy_logging_utility_vo import (
    LogEvent,
    Logger_Structured,
)

logger = Logger_Structured("api-service")


class LoggingMonitorAdapter(LoggingMonitorPort):
    """Unified adapter for logging, system monitoring, time, and notifications."""

    def __init__(self):
        self._process = psutil.Process()

    def info(self, msg: MessageVO) -> ToggleVO:
        extra = {"event": LogEvent.SYSTEM_INFO}
        logger.info(msg.value, extra=extra)
        return ToggleVO(value=True)

    def warning(self, msg: MessageVO) -> ToggleVO:
        extra = {"event": LogEvent.SYSTEM_WARNING}
        logger.warning(msg.value, extra=extra)
        return ToggleVO(value=True)

    def error(self, msg: MessageVO) -> ToggleVO:
        extra = {"event": LogEvent.SYSTEM_ERROR}
        logger.error(msg.value, extra=extra)
        return ToggleVO(value=True)

    def debug(self, msg: MessageVO) -> ToggleVO:
        extra = {"event": LogEvent.SYSTEM_DEBUG}
        logger.debug(msg.value, extra=extra)
        return ToggleVO(value=True)

    def now(self) -> float:
        return time.time()

    def now_ms(self) -> int:
        return int(time.time() * 1000)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def elapsed_since(self, start: float) -> float:
        return self.now() - start

    def health_check(self) -> bool:
        return True

    def emit(self, event_name: str, payload: object) -> ToggleVO:
        return ToggleVO(value=True)

    def subscribe(self, event_name: str, callback: Callable) -> ToggleVO:
        return ToggleVO(value=True)

    def get_process_memory_rss(self) -> int:
        return self._process.memory_info().rss

    def get_virtual_memory_percent(self) -> float:
        return psutil.virtual_memory().percent

    def get_virtual_memory_available(self) -> int:
        return psutil.virtual_memory().available

    def get_cpu_percent(self, interval: Optional[float] = None) -> float:
        return psutil.cpu_percent(interval=interval)

    def get_cpu_count(self) -> int:
        return psutil.cpu_count() or 1

    def get_virtual_memory_total(self) -> int:
        return psutil.virtual_memory().total

    def get_disk_usage(self, path: str) -> dict:
        usage = psutil.disk_usage(path)
        return {
            "free": usage.free,
            "total": usage.total,
            "used": usage.used,
            "percent": usage.percent,
        }
