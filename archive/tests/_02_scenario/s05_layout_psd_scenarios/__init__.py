"""
SCENARIO: LAYOUT PSD SCENARIOS
==============================

Tujuan (Goal):
--------------
Menguji kasus nyata tata letak elemen PSD yang kompleks, seperti layer
yang keluar dari canvas (negative coordinates) atau layer dengan dimensi
sangat besar.

Komponen Utama (Library):
-------------------------
1. test_psd_layout_correction     : Koreksi otomatis untuk layer yang off-canvas.
2. test_real_psd_via_orchestrator : Integrasi dengan file PSD mockup nyata.

Metode Pengujian:
-----------------
Scenario Testing. Menggunakan data input yang representative dari problem
dunia nyata (user-provided PSD mocks).

Penggunaan:
-----------
# Test suite execution
"""
