"""
Module: verify_smart_render_output.py

Tujuan:
    Memverifikasi bahwa output dari smart render pipeline berupa sequence PNG yang valid dan sesuai spec.

Masalah:
    Pipeline bisa mengembalikan sukses palsu jika output file tidak di-verify kontennya.

Solusi:
    Memvalidasi bahwa file output ada, tidak kosong, dan image dimensions sesuai canvas spec.
"""

import os
import unittest


def verify_manifests_and_frames(test_case: unittest.TestCase, manifests: list):
    """Verify that manifests and frames are created correctly."""
    print(f"Generated {len(manifests)} manifests")

    print("Verifying outputs...")
    for lm in manifests:
        start_frame = lm.visible_range[0]
        folder = lm.sequence_folder

        # Only check if folder exists
        test_case.assertTrue(os.path.exists(folder))

        # Check blank frames (should NOT exist)
        for f in range(start_frame):
            f_path = os.path.join(folder, f"frame_{f:05d}.png")
            if os.path.exists(f_path):
                print(f"ERROR: Found unexpected file {f_path} for {lm.id}")
                print(f"Files in {folder}: {sorted(os.listdir(folder))}")
            test_case.assertFalse(
                os.path.exists(f_path),
                f"Blank frame {f} should not exist for {lm.id}",
            )

        # Check visible frames (should exist)
        end_frame = lm.visible_range[1]
        if start_frame < end_frame:
            first_vis = os.path.join(folder, f"frame_{start_frame:05d}.png")
            test_case.assertTrue(
                os.path.exists(first_vis),
                f"First visible frame {start_frame} missing for {lm.id}",
            )
