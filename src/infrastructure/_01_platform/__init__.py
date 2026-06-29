"""
Module: _04_sanitation/__init__.py

Tujuan:
    Entry point untuk modul sanitasi kode.

Masalah:
    Kebutuhan akan alat pembersihan technical debt yang mudah diakses.

Solusi:
    Eksport OrphanScanner dan fungsi eksekusi scan otomatis.
"""
from .Orphan_Scanner import OrphanScanner, CodeAnalysisResult, run_orphan_scan

__version__ = "1.0.0"
__all__ = [
    "OrphanScanner",
    "CodeAnalysisResult", 
    "run_orphan_scan"
]

# Export the primary scanner as the default
OrphanDetector = OrphanScanner  # Alias for backward compatibility
