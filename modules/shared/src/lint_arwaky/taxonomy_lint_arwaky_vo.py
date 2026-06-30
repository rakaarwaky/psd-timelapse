# PURPOSE: Lint-arwaky value objects shared across enforcement surfaces

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LintRuleVO:
    code: str
    name: str
    description: str = ""
    severity: str = ""
    enabled: bool = True
    config: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LintFindingVO:
    rule_code: str
    file_path: str
    line_number: int = 0
    column: int = 0
    message: str = ""
    severity: str = ""
    context: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LintReportVO:
    path: str
    findings: tuple[LintFindingVO, ...] = field(default_factory=tuple)
    score: float = 100.0
    adapter_results: tuple[dict[str, Any], ...] = field(default_factory=tuple)
