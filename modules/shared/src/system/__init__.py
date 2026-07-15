"""
Module: shared.system

Purpose:
    Shared adapter-port contracts for the system module's three concerns:
    logging, job execution, and configuration management.
"""

from .contract_logging_adapter_port import LoggingAdapterPort, TimePort
from .contract_job_execution_port import JobExecutionPort
from .contract_config_adapter_port import ConfigAdapterPort

__all__ = [
    "LoggingAdapterPort",
    "TimePort",
    "JobExecutionPort",
    "ConfigAdapterPort",
]
