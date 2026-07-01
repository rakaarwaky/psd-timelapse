"""
Module: Demo_Filesystem.py

Tujuan:
    Skrip demonstrasi untuk modul Filesystem.

Masalah:
    Dibutuhkan contoh penggunaan praktis untuk memverifikasi fungsionalitas infrastruktur secara terisolasi.

Solusi:
    Menyediakan kode contoh yang menjalankan fitur utama modul tersebut dalam lingkungan mandiri.
"""

import os
import sys

# Ensure src is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))


from src.infrastructure._05_filesystem.providers.s3 import S3StorageProvider
from src.infrastructure._03_external._03_storage.Uploader_Multipart import (
    MultipartUploader,
)

# Constants for Demo
USE_MINIO = True
ENDPOINT_URL = "http://localhost:9000"
BUCKET_NAME = "demo-bucket-aes"


def create_dummy_large_file(filename: str, size_mb: int):
    """Create a dummy file of specific size."""
    with open(filename, "wb") as f:
        f.seek(size_mb * 1024 * 1024 - 1)
        f.write(b"\0")


def main():
    print("🚀 Starting Filesystem Infrastructure Demo")
    print("=" * 50)

    # 1. Bucket Manager -> S3Provider
    print("\n1. 📦 Testing S3 Storage Provider...")
    # Direct instantiation for demo purposes
    storage = S3StorageProvider(
        bucket_name=BUCKET_NAME,
        endpoint_url=ENDPOINT_URL,
        use_minio=USE_MINIO,
        access_key="minioadmin",
        secret_key="minioadmin",
    )

    # Create bucket (try/catch handled internally)
    success = storage.create_bucket()
    if success:
        print(f"   ✅ Bucket '{BUCKET_NAME}' ready.")
    else:
        print(f"   ❌ Failed to prepare bucket '{BUCKET_NAME}'.")

    # Upload small file
    with open("test_small.txt", "w") as f:
        f.write("Hello AES Filesystem!")

    if storage.upload("test_small.txt", "test_small.txt"):
        print("   ✅ Small file uploaded.")

    # 2. Presigned URL
    print("\n2. 🎫 Testing Presigned URL...")

    # Generate GET URL
    try:
        url = storage.get_url("test_small.txt")
        print(f"   ✅ Presigned URL generated: {url[:50]}... (truncated)")
    except Exception as e:
        print(f"   ❌ Failed to generate URL: {e}")

    # 3. Multipart Upload
    print("\n3. 🚚 Testing Multipart Uploader...")
    uploader = MultipartUploader(endpoint_url=ENDPOINT_URL, use_minio=USE_MINIO)

    # Create dummy 15MB file
    print("   Creating dummy 15MB file...")
    create_dummy_large_file("test_large.bin", 15)

    # Upload (Part size 5MB -> 3 parts)
    success = uploader.upload_large_file(BUCKET_NAME, "test_large.bin", part_size_mb=5)
    if success:
        print("   ✅ Multipart upload successful.")
    else:
        print("   ❌ Multipart upload failed.")

    # Cleanup local files
    try:
        os.remove("test_small.txt")
        os.remove("test_large.bin")
    except:
        pass

    print("\n" + "=" * 50)
    print("🎉 Filesystem Demo Completed!")


if __name__ == "__main__":
    main()
