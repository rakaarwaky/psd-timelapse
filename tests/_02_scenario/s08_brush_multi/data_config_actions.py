"""
Tujuan: Menentukan skenario action brush multi-layer dengan arah reveal berbeda.
Masalah: Konfigurasi lama tidak menyimpan arah/path sehingga reveal terlihat pop-up.
Solusi: Tambahkan metadata direction + easing per layer untuk dipetakan ke motion path.
"""

from tests._00_foundation.domain_imports import ActionType
from tests._00_foundation.domain_imports import Vector2

ACTIONS_CONFIG = [
    # (LayerID, ActionType, StartTime, Duration, Payload)
    {
        "layer_id": "GreenRect",
        "type": ActionType.BRUSH,
        "start": 0.0,
        "duration": 3.0,
        "easing": "ease_in_out_cubic",
        "payload": Vector2(0, 0),
    },
    {
        "layer_id": "YellowBox",
        "type": ActionType.BRUSH,
        "start": 3.0,
        "duration": 2.0,
        "easing": "ease_out_sine",
        "payload": Vector2(0, 0),
    },
    {
        "layer_id": "MagentaBox",
        "type": ActionType.BRUSH,
        "start": 5.0,
        "duration": 2.0,
        "easing": "ease_in_quad",
        "payload": Vector2(0, 0),
    },
]
