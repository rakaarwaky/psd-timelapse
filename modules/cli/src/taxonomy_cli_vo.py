"""CLI value objects — immutable domain data containers."""

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class CliMessageVO:
    """Represents a console message."""

    value: str


@dataclass(frozen=True)
class CliCommandNameVO:
    """Represents a CLI command name."""

    value: str


@dataclass(frozen=True)
class CliArgumentsVO:
    """Represents CLI arguments."""

    values: List[str]


@dataclass(frozen=True)
class CliOptionValueVO:
    """Represents a CLI option value."""

    value: str


@dataclass(frozen=True)
class CliDefaultValueVO:
    """Represents a default value."""

    value: str


@dataclass(frozen=True)
class CliTableHeadersVO:
    """Represents CLI table headers."""

    values: List[str]


@dataclass(frozen=True)
class CliTableRowsVO:
    """Represents CLI table rows."""

    values: List[List[str]]


@dataclass(frozen=True)
class CliParsedOptionsVO:
    """Represents parsed command options."""

    options: dict


@dataclass(frozen=True)
class ArgumentVO:
    """Represents a command argument."""

    name: str
    description: str
    required: bool = True
    default: Optional[str] = None


@dataclass(frozen=True)
class OptionVO:
    """Represents a command option."""

    name: str
    short_name: Optional[str]
    description: str
    required: bool = False
    default: Optional[str] = None


@dataclass(frozen=True)
class CommandVO:
    """Represents a CLI command."""

    name: str
    description: str
    arguments: List[ArgumentVO]
    options: List[OptionVO]


@dataclass(frozen=True)
class CliCommandListVO:
    """Represents a list of CLI commands."""

    commands: List[CommandVO]


@dataclass(frozen=True)
class CliParsedArgsAndOptionsVO:
    """Represents parsed CLI arguments and options."""

    arguments: CliArgumentsVO
    options: CliParsedOptionsVO


@dataclass(frozen=True)
class ResultVO:
    """Represents a CLI command result."""

    success: bool
    message: CliMessageVO
    data: Optional[dict] = None
