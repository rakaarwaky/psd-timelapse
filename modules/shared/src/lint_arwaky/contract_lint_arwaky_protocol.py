# PURPOSE: Shared lint-arwaky contracts for rule engine and report surfaces

from __future__ import annotations

from typing import Protocol, runtime_checkable

from modules.shared.src.lint_arwaky.taxonomy_lint_arwaky_vo import (
    LintFindingVO,
    LintReportVO,
    LintRuleVO,
)


@runtime_checkable
class LintRuleEngineProtocol(Protocol):
    def evaluate(self, rule: LintRuleVO) -> list[LintFindingVO]: ...


@runtime_checkable
class LintReportProtocol(Protocol):
    def build(self, findings: list[LintFindingVO]) -> LintReportVO: ...


@runtime_checkable
class LintRunnerProtocol(Protocol):
    def run(self, target_path: str) -> LintReportVO: ...
