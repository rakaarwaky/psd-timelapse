"""
Module: agent_scripting.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_scripting` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_scripting` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `ScriptingAgent` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_scripting.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable, Any
from abc import abstractmethod


@runtime_checkable
class ScriptingAgent(Protocol):
    """
    Role: The Scripter
    Responsibility: Executes procedural logic, automation scripts, and
    action sequences. Transforms user intent into executable commands.
    """

    @abstractmethod
    def analyze_layers(self, *args, **kwargs) -> Any:
        """Analyze layers for animation potential."""
        ...

    @abstractmethod
    def plan_timeline(self, *args, **kwargs) -> Any:
        """Plan a sequence of animation actions."""
        ...

    @abstractmethod
    def generate_manifest(self, *args, **kwargs) -> Any:
        """Generate a render manifest from a timeline plan."""
        ...

    @abstractmethod
    def execute_gpu_render(self, *args, **kwargs) -> Any:
        """Execute the render sequence on GPU."""
        ...
