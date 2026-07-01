from dataclasses import dataclass


@dataclass(frozen=True)
class ContextStaticHUD:
    enabled: bool = False
