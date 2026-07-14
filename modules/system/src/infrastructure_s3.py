"""
Module: providers/s3.py

Tujuan:
    Implementasi IStorageProvider menggunakan S3-Compatible API (AWS S3 / MinIO).

Masalah:
    Aplikasi memerlukan penyimpanan objek yang persisten, scalable, dan cloud-native untuk file PSD dan hasil render video.

Solusi:
    S3StorageProvider memanfaatkan library 'boto3' untuk berinteraksi dengan bucket S3, termasuk dukungan untuk presigned URL dan kebijakan bucket.
"""

import json
from typing import Any, Dict, Optional

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None

    class ClientError(Exception):
        pass


from modules.system.src.infrastructure_config_settings import config
from modules.system.src.infrastructure_structured_logger import Logger_Structured

from modules.system.src.contract_protocols import IStorageProvider

logger = Logger_Structured(__name__)


class S3StorageProvider(IStorageProvider):
    """S3-compatible storage provider (AWS S3, MinIO, etc.)."""

    def __init__(
        self,
        bucket_name: str,
        endpoint_url: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        use_minio: bool = False,
    ):
        self.bucket_name = bucket_name
        self.use_minio = use_minio

        # Use config values if not provided
        endpoint_url = endpoint_url or config.S3_ENDPOINT
        access_key = access_key or config.S3_ACCESS_KEY
        secret_key = secret_key or config.S3_SECRET_KEY

        if use_minio:
            self.s3_client = boto3.client(
                "s3",
                endpoint_url=endpoint_url or "http://localhost:9000",
                aws_access_key_id=access_key or "minioadmin",
                aws_secret_access_key=secret_key or "minioadmin",
            )
            logger.info(f"S3StorageProvider initialized for MinIO: {endpoint_url}")
        else:
            if endpoint_url:
                # For other S3-compatible services
                self.s3_client = boto3.client(
                    "s3",
                    endpoint_url=endpoint_url,
                    aws_access_key_id=access_key,
                    aws_secret_access_key=secret_key,
                )
                logger.info(
                    f"S3StorageProvider initialized for S3-compatible: {endpoint_url}"
                )
            else:
                # For AWS S3 (uses default credentials from environment/IAM)
                self.s3_client = boto3.client("s3")
                logger.info("S3StorageProvider initialized for AWS S3")

    def upload(self, source_path: str, destination_path: str) -> bool:
        """Upload file to S3 bucket."""
        try:
            with open(source_path, "rb") as file:
                self.s3_client.put_object(
                    Bucket=self.bucket_name, Key=destination_path, Body=file
                )
            logger.info(f"Uploaded to s3://{self.bucket_name}/{destination_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to upload to S3: {e}")
            return False

    def download(self, source_path: str, destination_path: str) -> bool:
        """Download file from S3 bucket."""
        try:
            with open(destination_path, "wb") as file:
                self.s3_client.download_fileobj(self.bucket_name, source_path, file)
            logger.info(f"Downloaded from s3://{self.bucket_name}/{source_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to download from S3: {e}")
            return False

    def exists(self, path: str) -> bool:
        """Check if file exists in S3 bucket."""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=path)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise

    def delete(self, path: str) -> bool:
        """Delete file from S3 bucket."""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=path)
            logger.info(f"Deleted s3://{self.bucket_name}/{path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete from S3: {e}")
            return False

    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Generate presigned URL for S3 object."""
        try:
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": path},
                ExpiresIn=expiry_minutes * 60,
            )
            logger.debug(
                f"Generated presigned URL for {path}, expires in {expiry_minutes} minutes"
            )
            return url
        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise

    # Additional S3-specific methods from original Manager_Bucket
    def create_bucket(self, bucket_name: Optional[str] = None) -> bool:
        """Create a new bucket."""
        try:
            bucket = bucket_name or self.bucket_name
            self.s3_client.create_bucket(Bucket=bucket)
            logger.info(f"Created bucket: {bucket}")
            return True
        except Exception as e:
            logger.error(f"Failed to create bucket: {e}")
            return False

    def set_bucket_policy(
        self, policy_json: Dict[str, Any], bucket_name: Optional[str] = None
    ) -> bool:
        """Set bucket policy."""
        try:
            bucket = bucket_name or self.bucket_name
            self.s3_client.put_bucket_policy(
                Bucket=bucket, Policy=json.dumps(policy_json)
            )
            logger.info(f"Set policy for bucket: {bucket}")
            return True
        except Exception as e:
            logger.error(f"Failed to set bucket policy: {e}")
            return False
