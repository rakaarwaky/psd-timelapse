"""
Module: dept_planning.py

Tujuan:
    Analysis results → Planning department output (Timeline)

Masalah:
    Planning needs analysis results and must produce a Timeline for downstream departments

Solusi:
    Department module that consumes analysis results and produces sequenced Timeline
"""

from types import MethodType, SimpleNamespace

from typing import Any


def _Dept_Planning____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Planning"


def _Dept_Planning__create_plan(self, analysis_report: Any) -> Any:
    print(
        f"   [Dept Planning] 📝 Planning for {len(analysis_report.detected_layers)} layers."
    )
    ProductionPlan = self.minister.import_production_plan_def(self.name)
    return ProductionPlan(steps=["intro", "loop", "outro"], estimated_duration=15.0)


def Dept_Planning(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Planning`."""
    _obj = SimpleNamespace(_capability_name="Dept_Planning")
    setattr(_obj, "create_plan", MethodType(_Dept_Planning__create_plan, _obj))
    _Dept_Planning____init__(_obj, *args, **kwargs)
    return _obj
