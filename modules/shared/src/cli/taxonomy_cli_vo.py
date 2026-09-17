"""Machine-readable value vocabulary for the PSD Timelapse CLI surface."""

from enum import StrEnum


class CliErrorCode(StrEnum):
    """Machine-readable identifiers for every CLI surface failure.

    The values are the tokens the CLI already prints on its prose error paths, so
    a human reading stdout and a machine parsing the JSON envelope agree on one
    vocabulary. ``EXECUTION_FAILED`` is the generic code for failures that carry no
    more specific CLI identifier.
    """

    USAGE_ERROR = "usage-error"
    UNKNOWN_COMMAND = "unknown-command"
    MISSING_FILE = "missing-file"
    VALIDATION_FAILED = "validation-failed"
    EXECUTION_FAILED = "execution-failed"


__all__ = ["CliErrorCode"]
