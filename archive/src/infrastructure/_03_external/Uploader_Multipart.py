"""
Module: Uploader_Multipart.py

Tujuan:
    Handler untuk upload file berukuran besar ke S3/MinIO menggunakan multipart upload.

Masalah:
    Upload file video atau PSD besar dalam satu request tunggal sering gagal karena timeout atau batasan network.

Solusi:
    MultipartUploader memecah file menjadi bagian-bagian kecil (parts) dan mengunggahnya secara paralel/sekuensial untuk keandalan yang lebih baik.
"""

import math
import os

import boto3
from botocore.exceptions import ClientError


class MultipartUploader:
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

    def upload_large_file(
        self, bucket_name, file_path, object_key=None, part_size_mb=5
    ):
        """
        Upload file besar dengan multipart
        """
        if object_key is None:
            object_key = os.path.basename(file_path)

        file_size = os.path.getsize(file_path)
        part_size = part_size_mb * 1024 * 1024
        num_parts = math.ceil(file_size / part_size)

        print(f"Starting multipart upload: {file_path} ({file_size} bytes)")
        print(f"Parts: {num_parts} @ {part_size_mb}MB each")

        # 1. Initiate multipart upload
        try:
            response = self.s3_client.create_multipart_upload(
                Bucket=bucket_name, Key=object_key
            )
            upload_id = response["UploadId"]
            print(f"Upload ID: {upload_id}")
        except ClientError as e:
            print(f"Failed to initiate upload: {e}")
            return False

        # 2. Upload parts
        parts = []
        try:
            with open(file_path, "rb") as file:
                for i in range(1, num_parts + 1):
                    print(f"Uploading part {i}/{num_parts}")
                    offset = (i - 1) * part_size
                    file.seek(offset)
                    data = file.read(part_size)

                    response = self.s3_client.upload_part(
                        Bucket=bucket_name,
                        Key=object_key,
                        PartNumber=i,
                        UploadId=upload_id,
                        Body=data,
                    )
                    parts.append({"PartNumber": i, "ETag": response["ETag"]})

            # 3. Complete upload
            self.s3_client.complete_multipart_upload(
                Bucket=bucket_name,
                Key=object_key,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},
            )
            print(f"Upload completed: {object_key}")
            return True

        except Exception as e:
            print(f"Upload failed: {e}")
            # 4. Abort if error
            self.s3_client.abort_multipart_upload(
                Bucket=bucket_name, Key=object_key, UploadId=upload_id
            )
            return False

    def resume_upload(self, bucket_name, object_key, upload_id, remaining_parts):
        """
        Resume upload yang terputus (simulasi)
        """
        # Implementasi resume dengan menyimpan state upload ID dan parts yang sudah terupload
        pass


# Contoh penggunaan
if __name__ == "__main__":
    uploader = MultipartUploader(use_minio=True, endpoint_url="http://localhost:9000")

    # Check if demo file exists before upload
    if os.path.exists("./large_video.mp4"):
        success = uploader.upload_large_file(
            bucket_name="bucket-public-assets",
            file_path="./large_video.mp4",
            object_key="user_uploads/video_verification.mp4",
            part_size_mb=5,  # 5MB per bagian
        )

        if success:
            print("✅ Upload berhasil!")
        else:
            print("❌ Upload gagal")
    else:
        print("ℹ️ Demo file './large_video.mp4' not found. Skipping usage example.")
