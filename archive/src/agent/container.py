"""
Module: container.py

Tujuan:
    Inversion of Control (IoC) Container sederhana.

Masalah:
    Ketergantungan antar kelas seringkali menyebabkan coupling yang tinggi dan sulit untuk melakukan testing dengan mock.

Solusi:
    Container menyediakan registry untuk Singleton dan Transient objects, memungkinkan resolusi dependensi secara dinamis (Dependency Injection).
"""

from typing import Any, Callable, Dict, Type, TypeVar, Optional

T = TypeVar("T")


class Container:
    """
    IoC Container for managing dependencies.
    Supports singleton and transient scopes.
    """

    def __init__(self) -> None:
        self._singletons: Dict[Type[Any], Any] = {}
        self._factories: Dict[Type[Any], Callable[[], Any]] = {}
        self._registry: Dict[Type[Any], Any] = {}

    def register_singleton(self, interface: Type[T], instance: T) -> None:
        """Register a pre-built instance as a singleton."""
        self._singletons[interface] = instance
        self._registry[interface] = instance

    def register_factory(self, interface: Type[T], factory: Callable[..., T]) -> None:
        """Register a factory function for transient resolution."""
        self._factories[interface] = factory

    def resolve(self, interface: Type[T]) -> T:
        """Resolve a dependency by interface."""
        if interface in self._singletons:
            return self._singletons[interface]

        if interface in self._factories:
            return self._factories[interface]()

        raise KeyError(f"No provider registered for {interface}")

    def get(self, interface: Type[T]) -> Optional[T]:
        """Safely try to resolve a dependency."""
        try:
            return self.resolve(interface)
        except KeyError:
            return None
