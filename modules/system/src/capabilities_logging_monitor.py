"""Infrastructure adapter for logging and system monitoring."""

import time
from typing import Optional

import psutil

from modules.shared.src.system.contract_logging_adapter_protocol import LoggingMonitorPort
from modules.shared.src.common.contract_adapter_protocol import LoggerPort, NotificationPort
from modules.shared.src.common.taxonomy_base_event import EventPayload
from modules.shared.src.common.taxonomy_common_vo import (
    CallbackVO,
    Duration,
    EventNameVO,
    MarkerVO,
    MessageVO,
    ScalarVO,
    ToggleVO,
)
from modules.shared.src.common.taxonomy_logging_utility_vo import (
    LogEvent,
    Logger_Structured,
)

logger = Logger_Structured("api-service")


class LoggingMonitorAdapter(LoggingMonitorPort, LoggerPort, NotificationPort):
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

    def now(self) -> ScalarVO:
        return ScalarVO(value=time.time())

    def now_ms(self) -> ScalarVO:
        return ScalarVO(value=float(int(time.time() * 1000)))

    def sleep(self, seconds: Duration) -> ToggleVO:
        time.sleep(seconds.seconds)
        return ToggleVO(value=True)

    def elapsed_since(self, marker: MarkerVO) -> Duration:
        return Duration(seconds=time.time() - marker.value)

    def health_check(self) -> ToggleVO:
        return ToggleVO(value=True)

    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO:
        return ToggleVO(value=True)

    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO:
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
