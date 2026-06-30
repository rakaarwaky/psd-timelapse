"""
Module: Generator_PresignedUrl.py

Tujuan:
    Generator URL akses sementara (presigned) untuk objek S3/MinIO.

Masalah:
    Memberikan akses publik ke bucket storage privat secara aman tanpa mengekspos kredensial permanen.

Solusi:
    PresignedURLGenerator memanfaatkan boto3 untuk menghasilkan URL GET/PUT dengan waktu kedaluwarsa yang dapat dikonfigurasi.
"""

from datetime import datetime, timedelta

import boto3


class PresignedURLGenerator:
    def __init__(self, endpoint_url=None, use_minio=False):
        if use_minio:
            self.s3_client = boto3.client(
                "s3",
                endpoint_url=endpoint_url,
                aws_access_key_id="minioadmin",
                aws_secret_access_key="minioadmin",
            )
        else:
            self.s3_client = boto3.client("s3")

    def generate_presigned_url(self, bucket_name, object_key, expiration_minutes=5):
        """
        Generate presigned URL untuk akses file privat
        """
        try:
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket_name, "Key": object_key},
                ExpiresIn=expiration_minutes * 60,  # konversi ke detik
            )
            return {
                "url": url,
                "expires_at": (
                    datetime.now() + timedelta(minutes=expiration_minutes)
                ).isoformat(),
                "object": object_key,
            }
        except Exception as e:
            return {"error": str(e)}

    def generate_upload_url(self, bucket_name, object_key, expiration_minutes=10):
        """
        Generate presigned URL untuk upload (put_object)
        """
        try:
            url = self.s3_client.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": bucket_name,
                    "Key": object_key,
                    "ContentType": "application/octet-stream",
                },
                ExpiresIn=expiration_minutes * 60,
            )
            return {
                "upload_url": url,
                "method": "PUT",
                "expires_at": (
                    datetime.now() + timedelta(minutes=expiration_minutes)
                ).isoformat(),
            }
        except Exception as e:
            return {"error": str(e)}
