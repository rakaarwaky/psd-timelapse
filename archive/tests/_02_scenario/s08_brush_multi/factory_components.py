"""
Tujuan: Membuat timeline skenario brush_multi dari data konfigurasi.
Masalah: Test skenario harus tetap tipis (tanpa logika domain).
Solusi: Hanya mapping config -> Action, seluruh logika brush/path ditangani di src.
"""

from tests._00_foundation.domain_imports import Action, TimelineEntity

from .data_config_actions import ACTIONS_CONFIG


def create_timeline_from_config():
    timeline = TimelineEntity()
    for cfg in ACTIONS_CONFIG:
        action_kwargs = dict(
            layer_id=cfg["layer_id"],
            reveal_style=cfg["type"],
            start_time=cfg["start"],
            duration=cfg["duration"],
            target_position=cfg["payload"],
        )
        if "easing" in cfg:
            action_kwargs["easing_name"] = cfg["easing"]
        if "metadata" in cfg:
            action_kwargs["metadata"] = cfg["metadata"]

        action = Action(**action_kwargs)
        timeline.calculate_add_action(action)
    return timeline
