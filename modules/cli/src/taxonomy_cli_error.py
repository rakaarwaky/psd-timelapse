"""CLI error types."""

from dataclasses import dataclass
from modules.shared.src.common.taxonomy_base_error import FatalError
from modules.shared.src.common.taxonomy_base_event import (
    ErrorCategory,
    ErrorMessage,
    ErrorContext,
)
from modules.shared.src.common.taxonomy_common_constant import Uuid
from modules.cli.src.taxonomy_cli_vo import CliCommandNameVO, CliMessageVO


@dataclass(frozen=True, kw_only=True)
class CliError(FatalError):
    """Base CLI error."""

    pass


@dataclass(frozen=True, kw_only=True)
class CommandNotFoundError(CliError):
    """Raised when a command is not found."""

    command_name: CliCommandNameVO

    @staticmethod
    def create(command_name: CliCommandNameVO) -> "CommandNotFoundError":
        return CommandNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory("cli.command_not_found"),
            message=ErrorMessage(f"Command not found: {command_name.value}"),
            context=ErrorContext(data={"command_name": command_name.value}),
            command_name=command_name,
        )


@dataclass(frozen=True, kw_only=True)
class ArgumentValidationError(CliError):
    """Raised when argument validation fails."""

    validation_message: CliMessageVO

    @staticmethod
    def create(validation_message: CliMessageVO) -> "ArgumentValidationError":
        return ArgumentValidationError(
            error_id=Uuid(),
            category=ErrorCategory("cli.argument_validation_error"),
            message=ErrorMessage(validation_message.value),
            context=ErrorContext(data={"validation_message": validation_message.value}),
            validation_message=validation_message,
        )
