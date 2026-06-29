"""
Module: numpy_adapter.py

Tujuan:
    Implementasi ArrayMathPort menggunakan library NumPy.

Masalah:
    Dibutuhkan komputasi matriks dan array berkinerja tinggi untuk pengolahan gambar dan koordinat di sistem render.

Solusi:
    NumpyMathAdapter membungkus fungsi-fungsi NumPy (zeros, eye, matmul, dll) agar sesuai dengan kontrak port yang didefinisikan Core.
"""
from typing import Any, Tuple
import numpy as np

from src.infrastructure._03_external.external_protocol import ArrayMathPort

class NumpyMathAdapter(ArrayMathPort):
    """
    Adapter for Numpy.
    """

    def zeros(self, shape: Tuple[int, ...], dtype: str = "float32") -> Any:
        return np.zeros(shape, dtype=dtype)

    def ones(self, shape: Tuple[int, ...], dtype: str = "float32") -> Any:
        return np.ones(shape, dtype=dtype)

    def array(self, object: Any, dtype: str | None = None) -> Any:
        return np.array(object, dtype=dtype)
        
    def as_type(self, array: Any, dtype: str) -> Any:
        return array.astype(dtype)
        
    def shape(self, array: Any) -> Tuple[int, ...]:
        return array.shape

    def multiply(self, x1: Any, x2: Any) -> Any:
        return np.multiply(x1, x2)
        
    def add(self, x1: Any, x2: Any) -> Any:
        return np.add(x1, x2)
        
    def subtract(self, x1: Any, x2: Any) -> Any:
        return np.subtract(x1, x2)

    def expand_dims(self, a: Any, axis: int) -> Any:
        return np.expand_dims(a, axis=axis)

    def sqrt(self, x: Any) -> Any:
        return np.sqrt(x)

    def abs(self, x: Any) -> Any:
        return np.abs(x)

    def where(self, condition: Any, x: Any, y: Any) -> Any:
        return np.where(condition, x, y)

    def create_grid(self, start: int, end: int) -> Tuple[Any, Any]:
        return np.ogrid[start:end, start:end]

    def power(self, x1: Any, x2: Any) -> Any:
        return np.power(x1, x2)

    def eye(self, n: int, m: int | None = None, dtype: str = "float32") -> Any:
        return np.eye(n, M=m, dtype=dtype)

    def radians(self, x: Any) -> Any:
        return np.radians(x)

    def cos(self, x: Any) -> Any:
        return np.cos(x)

    def sin(self, x: Any) -> Any:
        return np.sin(x)

    def inverse(self, a: Any) -> Any:
        return np.linalg.inv(a)

    def matmul(self, x1: Any, x2: Any) -> Any:
        return np.matmul(x1, x2)
