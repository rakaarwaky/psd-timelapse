"""
Module: Manager_CDN.py

Tujuan:
    Integrasi dengan AWS CloudFront untuk distribusi konten melalui CDN.

Masalah:
    Akses langsung ke bucket S3 dari berbagai lokasi geografis bisa lambat dan meningkatkan biaya egress data.

Solusi:
    CDNManager mengelola pembuatan distribusi CloudFront dan invalidasi cache untuk memastikan konten storage terkirim dengan latensi rendah.
"""

import time

import boto3
from botocore.exceptions import ClientError


class CDNManager:
    def __init__(self):
        self.s3_client = boto3.client("s3")
        self.cloudfront_client = boto3.client("cloudfront")

    def create_distribution(self, bucket_name, comment=""):
        """
        Membuat CloudFront distribution untuk bucket S3
        """
        try:
            # Referensi origin (S3 bucket)
            origin_id = f"S3-{bucket_name}"

            response = self.cloudfront_client.create_distribution(
                DistributionConfig={
                    "CallerReference": str(time.time()),  # Unique string
                    "Origins": {
                        "Quantity": 1,
                        "Items": [
                            {
                                "Id": origin_id,
                                "DomainName": f"{bucket_name}.s3.amazonaws.com",
                                "S3OriginConfig": {"OriginAccessIdentity": ""},
                            }
                        ],
                    },
                    "DefaultCacheBehavior": {
                        "TargetOriginId": origin_id,
                        "ForwardedValues": {
                            "QueryString": False,
                            "Cookies": {"Forward": "none"},
                        },
                        "TrustedSigners": {"Enabled": False, "Quantity": 0},
                        "ViewerProtocolPolicy": "allow-all",
                        "MinTTL": 0,
                        "DefaultTTL": 86400,  # 24 jam cache default
                        "MaxTTL": 31536000,
                    },
                    "Comment": comment,
                    "Enabled": True,
                }
            )

            distribution_id = response["Distribution"]["Id"]
            domain_name = response["Distribution"]["DomainName"]

            print(f"✅ Distribution created: {distribution_id}")
            print(f"🌐 CDN Domain: {domain_name}")

            return {
                "distribution_id": distribution_id,
                "domain_name": domain_name,
                "status": response["Distribution"]["Status"],
            }

        except ClientError as e:
            print(f"❌ Failed to create distribution: {e}")
            return None

    def invalidate_cache(self, distribution_id, paths):
        """
        Invalidate cache CDN (force refresh)
        """
        try:
            response = self.cloudfront_client.create_invalidation(
                DistributionId=distribution_id,
                InvalidationBatch={
                    "Paths": {"Quantity": len(paths), "Items": paths},
                    "CallerReference": str(time.time()),
                },
            )
            print(f"✅ Cache invalidation created: {response['Invalidation']['Id']}")
            return response["Invalidation"]["Id"]
        except ClientError as e:
            print(f"❌ Failed to invalidate cache: {e}")
            return None

    def upload_with_cdn(self, bucket_name, file_path, object_key):
        """
        Upload file ke S3 yang sudah di-CDN
        """
        try:
            self.s3_client.upload_file(file_path, bucket_name, object_key)
            print(f"✅ File uploaded to S3: {object_key}")

            # Set metadata untuk caching
            self.s3_client.put_object_acl(
                Bucket=bucket_name, Key=object_key, ACL="public-read"
            )

            # URL akhir melalui CDN (harus dikonfigurasi manual terlebih dahulu)
            cdn_url = f"https://your-distribution-id.cloudfront.net/{object_key}"
            print(f"🌐 CDN URL: {cdn_url}")

            return cdn_url
        except ClientError as e:
            print(f"❌ Upload failed: {e}")
            return None


# Contoh penggunaan
if __name__ == "__main__":
    cdn = CDNManager()

    # 1. Buat distribution untuk bucket public
    # distribution = cdn.create_distribution(
    #     bucket_name="bucket-public-assets",
    #     comment="CDN untuk assets publik"
    # )

    # 2. Upload file baru
    try:
        cdn_url = cdn.upload_with_cdn(
            bucket_name="bucket-public-assets",
            file_path="./logo.png",
            object_key="branding/logo.png",
        )
    except Exception as e:
        print(f"Skipping CDN demo due to error (e.g., credentials): {e}")
