"""
Module: dept_generation.py

Tujuan:
    Timeline → Generation department output (Actions)

Masalah:
    Generation needs Timeline and must produce concrete Actions with timing

Solusi:
    Department module that generates Actions from Timeline with duration and path assignment
"""

from types import MethodType, SimpleNamespace

from typing import Any


def _Dept_Generation____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Generation"


def _Dept_Generation__generate_assets(self, plan: Any) -> Any:
    print(f"   [Dept Generation] 🎨 Generating {len(plan.steps)} steps...")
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
