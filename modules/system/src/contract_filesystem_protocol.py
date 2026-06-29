"""
Module: filesystem_protocol.py

Tujuan:
    Facade internal untuk impor dari Core ke modul Filesystem.

Masalah:
    Abstraksi detail domain agar tidak bocor langsung ke implementasi provider storage yang spesifik (seperti boto3).

Solusi:
    Menyediakan interface dan tipe data yang dibutuhkan oleh modul filesystem dari layer Core.
"""
# Import Taxonomy elements needed by Filesystem module here

__all__ = []
