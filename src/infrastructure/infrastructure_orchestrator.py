"""
Module: infrastructure_orchestrator.py

Purpose:
    Base protocol for all infrastructure orchestrators.

Problem:
    Standardization is needed for how each infrastructure module (Platform, Persistence, External, etc.) manages initialization and shutdown lifecycle.

Solution:
    Defines runtime_checkable Protocol 'InfraOrchestrator' that requires async initialize() and shutdown() methods.
"""
from typing import Dict, Any, Protocol, runtime_checkable

@runtime_checkable
class InfraOrchestrator(Protocol):
    """
    Protocol for infrastructure orchestrators.
    
    Each infrastructure module should have an orchestrator that implements this protocol
    to handle initialization and shutdown of its components.
    """
    
    async def initialize(self) -> Dict[str, Any]:
        """
        Initialize the infrastructure module.
        
        Returns:
            Dict[str, Any]: A dictionary of initialized components/services exposed by this module.
        """
        ...

    async def shutdown(self) -> None:
        """
        Shutdown the infrastructure module and release resources.
        """
        ...
