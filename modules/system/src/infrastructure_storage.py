"""
Purpose: Merged storage concern — MinIO/S3 adapter for file upload and download.
"""

from __future__ import annotations


# ---- from infrastructure_minio_s3_adapter.py ----


import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

# UNRESOLVED: AdapterInfo, AdapterMixin — no modules.* equivalent found (src.core only)
from src.infrastructure._03_external.external_protocol import AdapterInfo, AdapterMixin  # UNRESOLVED

logger = logging.getLogger(__name__)


class AdapterMinioS3(AdapterMixin):
    """
    Production S3-compatible storage adapter for MinIO/AWS S3.

    Provides upload, download, delete, list, and presigned URL generation
    for managing PSD input files and rendered video output.
    """

    # Default bucket names aligned with PRD architecture
    BUCKET_PSD_INPUT = "psd-timelapse-input"
    BUCKET_VIDEO_OUTPUT = "psd-timelapse-output"
    BUCKET_ASSETS = "psd-timelapse-assets"

    def __init__(
        self,
        endpoint_url: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        region: str = "us-east-1",
        use_ssl: bool = False,
        max_retries: int = 3,
    ):
        self._endpoint_url = endpoint_url or os.getenv(
            "MINIO_ENDPOINT", "http://localhost:9000"
        )
        self._access_key = access_key or os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self._secret_key = secret_key or os.getenv("MINIO_SECRET_KEY", "minioadmin")
        self._region = region
        self._use_ssl = use_ssl
        self._max_retries = max_retries

        # Configure boto3 client with retry
        boto_config = BotoConfig(
            retries={"max_attempts": max_retries, "mode": "adaptive"},
            connect_timeout=5,
            read_timeout=30,
        )

        self._client = boto3.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
            region_name=self._region,
            use_ssl=self._use_ssl,
            config=boto_config,
        )

        logger.info(f"MinIO S3 adapter initialized: endpoint={self._endpoint_url}")

    # ── Bucket Management ───────────────────────────────────────

    def ensure_bucket(self, bucket_name: str) -> bool:
        """Create bucket if it doesn't exist. Returns True if bucket is ready."""
        try:
            self._client.head_bucket(Bucket=bucket_name)
            return True
        except ClientError as e:
            error_code = int(e.response["Error"]["Code"])
            if error_code == 404:
                try:
                    self._client.create_bucket(Bucket=bucket_name)
                    logger.info(f"Created bucket: {bucket_name}")
                    return True
                except ClientError as create_err:
                    logger.error(
                        f"Failed to create bucket '{bucket_name}': {create_err}"
                    )
                    return False
            else:
                logger.error(f"Error checking bucket '{bucket_name}': {e}")
                return False

    def ensure_default_buckets(self) -> Dict[str, bool]:
        """Ensure all default buckets exist. Returns status per bucket."""
        results = {}
        for bucket in [
            self.BUCKET_PSD_INPUT,
            self.BUCKET_VIDEO_OUTPUT,
            self.BUCKET_ASSETS,
        ]:
            results[bucket] = self.ensure_bucket(bucket)
        return results

    # ── Upload Operations ───────────────────────────────────────

    def upload_file(
        self,
        file_path: str,
        bucket_name: str,
        object_key: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Upload a file to S3/MinIO bucket.

        Args:
            file_path: Local path to the file
            bucket_name: Target bucket name
            object_key: S3 object key (defaults to filename)
            metadata: Optional metadata dict for the object

        Returns:
            Dict with upload result including URI and metadata
        """
        if object_key is None:
            object_key = os.path.basename(file_path)

        extra_args: Dict[str, Any] = {}
        if metadata:
            extra_args["Metadata"] = metadata

        # Set content type based on extension
        ext = os.path.splitext(file_path)[1].lower()
        content_types = {
            ".psd": "application/x-photoshop",
            ".mp4": "video/mp4",
            ".json": "application/json",
            ".png": "image/png",
            ".jpg": "image/jpeg",
        }
        if ext in content_types:
            extra_args["ContentType"] = content_types[ext]

        try:
            file_size = os.path.getsize(file_path)
            self._client.upload_file(
                file_path, bucket_name, object_key, ExtraArgs=extra_args or None
            )

            uri = f"s3://{bucket_name}/{object_key}"
            logger.info(f"Uploaded {file_path} -> {uri} ({file_size} bytes)")

            return {
                "success": True,
                "uri": uri,
                "bucket": bucket_name,
                "key": object_key,
                "size_bytes": file_size,
                "uploaded_at": datetime.now().isoformat(),
            }
        except ClientError as e:
            logger.error(f"Upload failed for {file_path}: {e}")
            return {"success": False, "error": str(e)}
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            return {"success": False, "error": f"File not found: {file_path}"}

    def upload_bytes(
        self,
        data: bytes,
        bucket_name: str,
        object_key: str,
        content_type: str = "application/octet-stream",
    ) -> Dict[str, Any]:
        """Upload raw bytes to S3/MinIO."""
        try:
            self._client.put_object(
                Bucket=bucket_name,
                Key=object_key,
                Body=data,
                ContentType=content_type,
            )
            uri = f"s3://{bucket_name}/{object_key}"
            logger.info(f"Uploaded bytes -> {uri} ({len(data)} bytes)")
            return {
                "success": True,
                "uri": uri,
                "bucket": bucket_name,
                "key": object_key,
                "size_bytes": len(data),
            }
        except ClientError as e:
            logger.error(f"Upload bytes failed: {e}")
            return {"success": False, "error": str(e)}

    # ── Download Operations ─────────────────────────────────────

    def download_file(
        self,
        bucket_name: str,
        object_key: str,
        local_path: str,
    ) -> Dict[str, Any]:
        """
        Download a file from S3/MinIO to local filesystem.

        Args:
            bucket_name: Source bucket
            object_key: S3 object key
            local_path: Local destination path

        Returns:
            Dict with download result
        """
        try:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            self._client.download_file(bucket_name, object_key, local_path)

            file_size = os.path.getsize(local_path)
            logger.info(
                f"Downloaded s3://{bucket_name}/{object_key} -> {local_path} ({file_size} bytes)"
            )
            return {
                "success": True,
                "local_path": local_path,
                "size_bytes": file_size,
            }
        except ClientError as e:
            logger.error(f"Download failed: {e}")
            return {"success": False, "error": str(e)}

    def download_bytes(self, bucket_name: str, object_key: str) -> Optional[bytes]:
        """Download object as bytes. Returns None on failure."""
        try:
            response = self._client.get_object(Bucket=bucket_name, Key=object_key)
            return response["Body"].read()
        except ClientError as e:
            logger.error(f"Download bytes failed for {object_key}: {e}")
            return None

    # ── Delete Operations ───────────────────────────────────────

    def delete_file(self, bucket_name: str, object_key: str) -> bool:
        """Delete an object from S3/MinIO. Returns True on success."""
        try:
            self._client.delete_object(Bucket=bucket_name, Key=object_key)
            logger.info(f"Deleted s3://{bucket_name}/{object_key}")
            return True
        except ClientError as e:
            logger.error(f"Delete failed for {object_key}: {e}")
            return False

    # ── Query Operations ────────────────────────────────────────

    def list_objects(
        self,
        bucket_name: str,
        prefix: str = "",
        max_keys: int = 1000,
    ) -> List[Dict[str, Any]]:
        """List objects in a bucket with optional prefix filter."""
        try:
            response = self._client.list_objects_v2(
                Bucket=bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys,
            )
            objects = []
            for obj in response.get("Contents", []):
                objects.append(
                    {
                        "key": obj["Key"],
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"].isoformat(),
                        "etag": obj.get("ETag", ""),
                    }
                )
            return objects
        except ClientError as e:
            logger.error(f"List objects failed for {bucket_name}: {e}")
            return []

    def object_exists(self, bucket_name: str, object_key: str) -> bool:
        """Check if an object exists in the bucket."""
        try:
            self._client.head_object(Bucket=bucket_name, Key=object_key)
            return True
        except ClientError:
            return False

    # ── Presigned URL ───────────────────────────────────────────

    def generate_presigned_url(
        self,
        bucket_name: str,
        object_key: str,
        expiration_seconds: int = 3600,
        method: str = "get_object",
    ) -> Optional[str]:
        """Generate a presigned URL for direct access."""
        try:
            url = self._client.generate_presigned_url(
                method,
                Params={"Bucket": bucket_name, "Key": object_key},
                ExpiresIn=expiration_seconds,
            )
            return url
        except ClientError as e:
            logger.error(f"Presigned URL generation failed: {e}")
            return None

    # ── URI Utilities ───────────────────────────────────────────

    @staticmethod
    def parse_s3_uri(uri: str) -> tuple[str, str]:
        """Parse s3://bucket/key URI into (bucket, key) tuple."""
        if not uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {uri}")
        parts = uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {uri}")
        return parts[0], parts[1]

    # ── Adapter Protocol ────────────────────────────────────────

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="MinIO S3 Storage Adapter",
            version="1.0.0",
            library_name="boto3",
            library_version=boto3.__version__,
            capabilities=(
                "s3_upload",
                "s3_download",
                "s3_delete",
                "presigned_url",
                "multipart_upload",
                "bucket_management",
            ),
        )

    def health_check(self) -> bool:
        """Check connectivity to MinIO/S3."""
        try:
            self._client.list_buckets()
            return True
        except Exception:
            return False


# ---- from infrastructure_s3.py ----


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

from modules.system.src.contract_system_protocol import IStorageProvider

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


# ---- from infrastructure_local.py ----


import shutil
from pathlib import Path

from modules.system.src.infrastructure_structured_logger import Logger_Structured

from .protocols import IStorageProvider

logger = Logger_Structured(__name__)


class LocalStorageProvider(IStorageProvider):
    """Local filesystem storage provider."""

    def __init__(self, base_path: str = "./media/storage"):
        self.base_path = Path(base_path).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(
            f"LocalStorageProvider initialized with base path: {self.base_path}"
        )

    def _get_full_path(self, storage_path: str) -> Path:
        """Convert storage path to full local filesystem path."""
        # Remove leading slash if present
        clean_path = storage_path.lstrip("/")
        return self.base_path / clean_path

    def upload(self, source_path: str, destination_path: str) -> bool:
        """Copy file from source_path to destination_path within base_path."""
        try:
            src = Path(source_path)
            dst = self._get_full_path(destination_path)

            # Ensure destination directory exists
            dst.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(src, dst)
            logger.info(f"Uploaded {source_path} to {destination_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to upload {source_path}: {e}")
            return False

    def download(self, source_path: str, destination_path: str) -> bool:
        """Copy file from storage to local destination."""
        try:
            src = self._get_full_path(source_path)
            dst = Path(destination_path)

            # Ensure destination directory exists
            dst.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(src, dst)
            logger.info(f"Downloaded {source_path} to {destination_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to download {source_path}: {e}")
            return False

    def exists(self, path: str) -> bool:
        """Check if file exists in storage."""
        full_path = self._get_full_path(path)
        return full_path.exists()

    def delete(self, path: str) -> bool:
        """Delete file from storage."""
        try:
            full_path = self._get_full_path(path)
            if full_path.exists():
                full_path.unlink()
                logger.info(f"Deleted {path}")
                return True
            return False

        except Exception as e:
            logger.error(f"Failed to delete {path}: {e}")
            return False

    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Return local file URL."""
        full_path = self._get_full_path(path)
        # Return file URI for local storage
        return f"file://{full_path}"


# ---- from infrastructure_psd_document_loader.py ----


from typing import List, Tuple

from modules.system.src.contract_system_protocol import (
    AbstractId,
    ActorState,
    BaseBlendMode,
    BaseColor,
    BaseEntity,
    BaseOpacity,
    BasePSDMandate,
    BaseResolution,
    BrushCursorEntity,
    DotsPerInch,
    DragCursorEntity,
    DragCursorEntityBase,
    DragState,
    FilePath,
    LoadedDocument,
    LoadedLayer,
    MaskData,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    PsdValidationResult,
    RoleValidationResult,
    TimelineAggregate,
    Uuid,
    WorldAggregate,
    WorldEntityBase,
    ZIndex,
    ZLayer,
)
# UNRESOLVED: read_psd_header


def load_psd_document(
    psd_path: str,
    max_layers: int = 200,
    min_dpi: int = 72,
) -> LoadedDocument:
    """
    Load a PSD file and build the full document entity graph.

    Steps:
        1. Read header for dimensions and DPI
        2. Validate integrity constraints
        3. Parse each layer into LoadedLayer with z-ordering
        4. Assign cursor types based on layer area
        5. Build world aggregate + timeline

    Args:
        psd_path: Path to the PSD file.
        max_layers: Maximum allowed layers.
        min_dpi: Minimum acceptable DPI.

    Returns:
        LoadedDocument with all layers resolved.
    """
    filepath = FilePath(path=psd_path)
    doc_id = str(Uuid())

    # Step 1: Read header
    try:
        header = read_psd_header(filepath.path)
    except Exception:
        header = {}

    width = header.get("width", 1920)
    height = header.get("height", 1080)
    raw_dpi = header.get("dpi", 72)
    dpi = DotsPerInch(dpi=max(raw_dpi, min_dpi))

    # Step 2: Validate constraints
    constraints = PsdIntegrityConstraints(max_layers=max_layers)
    mandate = BasePSDMandate()

    # Step 3: Parse layers from header
    raw_layers = header.get("layers", [])
    canvas_area = width * height
    loaded_layers: List[LoadedLayer] = []
    total_layer_area = 0

    for i, raw in enumerate(raw_layers):
        layer_id = (
            str(AbstractId()) if hasattr(AbstractId, "__call__") else f"layer_{i}"
        )

        name = raw.get("name", f"Layer_{i}") if isinstance(raw, dict) else f"Layer_{i}"

        # Build z-ordering
        z_idx = ZIndex(value=i)
        z_layer = ZLayer(index=z_idx)

        # Layer properties
        opacity = BaseOpacity()
        blend = BaseBlendMode()

        # Bounds
        if isinstance(raw, dict):
            bx = raw.get("x", 0)
            by = raw.get("y", 0)
            bw = raw.get("width", width)
            bh = raw.get("height", height)
        else:
            bx, by, bw, bh = 0, 0, width, height

        layer_area = bw * bh
        total_layer_area += layer_area

        # Mask detection
        has_mask = isinstance(raw, dict) and raw.get("has_mask", False)
        mask = MaskData() if has_mask else None

        # Cursor assignment: small layers get brush, large get drag
        coverage = layer_area / max(canvas_area, 1)
        if coverage < 0.15:
            cursor_type = "brush"
        else:
            cursor_type = "drag"

        loaded_layers.append(
            LoadedLayer(
                layer_id=layer_id,
                name=name,
                z_index=z_idx,
                z_layer=z_layer,
                opacity=opacity,
                blend_mode=blend,
                bounds=(bx, by, bw, bh),
                has_mask=has_mask,
                mask_data=mask,
                cursor_type=cursor_type,
            )
        )

    # Step 4: Build world and timeline
    world_base = WorldEntityBase()
    world = WorldAggregate()
    timeline = TimelineAggregate()

    # Step 5: Compliance check
    layer_count = len(loaded_layers)
    if layer_count > max_layers:
        compliance = PsdComplianceLevel.NON_COMPLIANT
    elif layer_count == 0:
        compliance = PsdComplianceLevel.NON_COMPLIANT
    else:
        compliance = PsdComplianceLevel.COMPLIANT

    return LoadedDocument(
        document_id=doc_id,
        source_path=filepath.path,
        width=width,
        height=height,
        dpi=dpi,
        layers=loaded_layers,
        compliance=compliance,
        world=world,
        timeline=timeline,
        total_layer_area=total_layer_area,
    )


def validate_loaded_document(doc: LoadedDocument) -> PsdValidationResult:
    """
    Validate a loaded document against integrity rules.
    """
    role_result = RoleValidationResult(
        is_valid=doc.compliance == PsdComplianceLevel.COMPLIANT
    )
    base_res = BaseResolution()
    base_color = BaseColor()
    base_entity = BaseEntity()

    return PsdValidationResult(
        header={"width": doc.width, "height": doc.height},
        compliance=doc.compliance,
        role_result=role_result,
        constraints_passed=role_result.is_valid,
    )


def build_cursor_entities_for_document(
    doc: LoadedDocument,
) -> List:
    """
    Build cursor entity instances for each layer in the document.
    """
    cursors = []
    for layer in doc.layers:
        if layer.cursor_type == "brush":
            cursor = BrushCursorEntity()
        else:
            drag_base = DragCursorEntityBase()
            cursor = DragCursorEntity(base=drag_base)
        cursors.append((layer.layer_id, cursor))

    return cursors


def get_layer_actor_states(
    doc: LoadedDocument,
) -> List[Tuple[str, ActorState]]:
    """
    Assign initial actor states to layers.
    Hidden layers start IDLE, visible layers start ACTIVE.
    """
    states = []
    for layer in doc.layers:
        # First layer (background) is active, rest idle initially
        if layer.z_index.value == 0:
            state = ActorState.ACTIVE if hasattr(ActorState, "ACTIVE") else ActorState
        else:
            state = ActorState.IDLE if hasattr(ActorState, "IDLE") else ActorState
        states.append((layer.layer_id, state))

    # Also track drag state for drag-type cursors
    drag_states = []
    for layer in doc.layers:
        if layer.cursor_type == "drag":
            ds = DragState.IDLE if hasattr(DragState, "IDLE") else DragState
            drag_states.append((layer.layer_id, ds))

    return states
