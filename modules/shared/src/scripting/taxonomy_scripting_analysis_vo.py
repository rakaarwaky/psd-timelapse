"""Classification value object for the active Scripting pipeline."""

from dataclasses import dataclass

from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO


@dataclass
class ClassificationResult:
    """Describe one layer's supported static, brush, or drag behavior."""

    category: str
    reveal_style: RevealStyleVO
    reason: str = ""
    motion: str = ""
    source_direction: str = ""


__all__ = ["ClassificationResult"]
