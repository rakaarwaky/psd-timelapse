# PURPOSE: Cursor handler protocol (contract layer).

from abc import ABC, abstractmethod


class CursorHandlerProtocol(ABC):
    """Protocol for cursor handler capabilities."""

    @abstractmethod
    def create_cursor_entity(self, world_id, **kwargs):
        ...

    @abstractmethod
    def update_cursor_state(self, entity, state):
        ...

    @abstractmethod
    def validate_cursor_interaction(self, entity, action) -> bool:
        ...
