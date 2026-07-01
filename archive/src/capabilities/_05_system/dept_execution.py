"""
Module: dept_execution.py

Tujuan:
    Actions → Execution department output (executed script)

Masalah:
    Execution needs Actions and must produce the final script result

Solusi:
    Department module that executes the action sequence and validates the result
"""

from types import MethodType, SimpleNamespace

from typing import Any


def _Dept_Execution____init__(self, minister):
    self.minister = minister
    self.name = "Dept_Execution"


def _Dept_Execution__execute_final(self, assets: Any) -> str:
    count = len(assets.frame_files)
    print(
        f"   [Dept Execution] 🚀 Rendering {count} frames (Size: {assets.total_size}MB)..."
    )
    return "FINAL_DELIVERY_V2.mp4"


def Dept_Execution(*args, **kwargs):
    """Factory compatibility wrapper replacing class `Dept_Execution`."""
    _obj = SimpleNamespace(_capability_name="Dept_Execution")
    setattr(_obj, "execute_final", MethodType(_Dept_Execution__execute_final, _obj))
    _Dept_Execution____init__(_obj, *args, **kwargs)
    return _obj
