"""
Module: capabilities_departments.py

Tujuan:
    Consolidated department modules for the PSD pipeline.
    Each department transforms input from the previous department.

Masalah:
    Multiple small department files (30 lines each) with similar structure
    scattered across the module.

Solusi:
    Menggabungkan semua departemen (Analysis, Planning, Generation, Execution)
    ke dalam satu file untuk organisasi yang lebih baik.
"""

from types import MethodType, SimpleNamespace
from typing import Any


# ============================================================
# Department: Analysis
# ============================================================


def _Dept_Analysis____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Analysis"


def _Dept_Analysis__analyze_input(self, filename: str) -> Any:
    RawInput = self.minister.import_raw_input_def(self.name)
    input_obj = RawInput(filename=filename, size_mb=50.0)
    print(f"   [Dept Analysis] Analyzing {input_obj.filename}...")
    AnalysisReport = self.minister.import_analysis_report_def(self.name)
    return AnalysisReport(
        complexity_score=99, detected_layers=["bg", "hero", "particles"]
    )


def Dept_Analysis(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Analysis`."""
    _obj = SimpleNamespace(_capability_name="Dept_Analysis")
    setattr(_obj, "analyze_input", MethodType(_Dept_Analysis__analyze_input, _obj))
    _Dept_Analysis____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Planning
# ============================================================


def _Dept_Planning____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Planning"


def _Dept_Planning__create_plan(self, analysis_report: Any) -> Any:
    print(
        f"   [Dept Planning] Planning for {len(analysis_report.detected_layers)} layers."
    )
    ProductionPlan = self.minister.import_production_plan_def(self.name)
    return ProductionPlan(steps=["intro", "loop", "outro"], estimated_duration=15.0)


def Dept_Planning(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Planning`."""
    _obj = SimpleNamespace(_capability_name="Dept_Planning")
    setattr(_obj, "create_plan", MethodType(_Dept_Planning__create_plan, _obj))
    _Dept_Planning____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Generation
# ============================================================


def _Dept_Generation____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Generation"


def _Dept_Generation__generate_assets(self, plan: Any) -> Any:
    print(f"   [Dept Generation] Generating {len(plan.steps)} steps...")
    RenderAssets = self.minister.get_render_assets_def(self.name)
    return RenderAssets(
        frame_files=["f001.png", "f002.png", "f003.png"], total_size=120.5
    )


def Dept_Generation(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Generation`."""
    _obj = SimpleNamespace(_capability_name="Dept_Generation")
    setattr(
        _obj, "generate_assets", MethodType(_Dept_Generation__generate_assets, _obj)
    )
    _Dept_Generation____init__(_obj, *args, **kwargs)
    return _obj


# ============================================================
# Department: Execution
# ============================================================


def _Dept_Execution____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Execution"


def _Dept_Execution__execute_final(self, assets: Any) -> str:
    count = len(assets.frame_files)
    print(
        f"   [Dept Execution] Rendering {count} frames (Size: {assets.total_size}MB)..."
    )
    return "FINAL_DELIVERY_V2.mp4"


def Dept_Execution(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Execution`."""
    _obj = SimpleNamespace(_capability_name="Dept_Execution")
    setattr(_obj, "execute_final", MethodType(_Dept_Execution__execute_final, _obj))
    _Dept_Execution____init__(_obj, *args, **kwargs)
    return _obj
