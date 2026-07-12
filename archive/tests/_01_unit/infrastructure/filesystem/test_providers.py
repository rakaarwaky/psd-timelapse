"""
Tujuan:
    Provide unit tests for Filesystem providers.
Masalah:
    Storage operations (Lokal, S3) must strictly adhere to the IStorageProvider protocol.
Solusi:
    Implement tests for `LocalStorageProvider` and mock `boto3` for `S3StorageProvider`.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    LocalStorageProvider,
    S3StorageProvider,
)


class TestLocalStorageProvider:
    @pytest.fixture
    def local_provider(self, tmp_path):
        return LocalStorageProvider(base_path=str(tmp_path / "storage"))

    def test_upload_and_exists(self, local_provider, tmp_path):
        # Create a test file
        src_file = tmp_path / "test_source.txt"
        src_file.write_text("hello world")

        # Upload
        dest_path = "uploads/test.txt"
        assert local_provider.upload(str(src_file), dest_path) is True

        # Check exists
        assert local_provider.exists(dest_path) is True

        # Verify content
        full_dest = local_provider._get_full_path(dest_path)
        assert full_dest.read_text() == "hello world"

    def test_download(self, local_provider, tmp_path):
        # Setup stored file
        dest_path = "downloads/source.txt"
        full_dest = local_provider._get_full_path(dest_path)
        full_dest.parent.mkdir(parents=True, exist_ok=True)
        full_dest.write_text("download me")

        # Download
        target_file = tmp_path / "target.txt"
        assert local_provider.download(dest_path, str(target_file)) is True
        assert target_file.read_text() == "download me"

    def test_delete(self, local_provider, tmp_path):
        dest_path = "to_delete.txt"
        full_dest = local_provider._get_full_path(dest_path)
        full_dest.write_text("delete me")

        assert local_provider.exists(dest_path) is True
        assert local_provider.delete(dest_path) is True
        assert local_provider.exists(dest_path) is False

    def test_get_url(self, local_provider):
        dest_path = "my_file.txt"
        url = local_provider.get_url(dest_path)
        assert url.startswith("file://")
        assert dest_path in url


class TestS3StorageProvider:
    @pytest.fixture
    def mock_boto(self):
        with patch("src.infrastructure._05_filesystem.providers.s3.boto3") as mock_boto:
            mock_client = MagicMock()
            mock_boto.client.return_value = mock_client
            yield mock_client

    @pytest.fixture
    def s3_provider(self, mock_boto):
        return S3StorageProvider(
            bucket_name="test-bucket",
            endpoint_url="http://localhost:9000",
            access_key="test",
            secret_key="test",
            use_minio=True,
        )

    def test_upload(self, s3_provider, mock_boto, tmp_path):
        src_file = tmp_path / "s3_upload.txt"
        src_file.write_text("s3 content")

        result = s3_provider.upload(str(src_file), "remote/path.txt")
        assert result is True
        mock_boto.put_object.assert_called_once()

    def test_download(self, s3_provider, mock_boto, tmp_path):
        dest_file = tmp_path / "s3_download.txt"

        result = s3_provider.download("remote/path.txt", str(dest_file))
        assert result is True
        mock_boto.download_fileobj.assert_called_once()

    def test_delete(self, s3_provider, mock_boto):
        result = s3_provider.delete("remote/path.txt")
        assert result is True
        mock_boto.delete_object.assert_called_once_with(
            Bucket="test-bucket", Key="remote/path.txt"
        )

    def test_get_url(self, s3_provider, mock_boto):
        mock_boto.generate_presigned_url.return_value = "http://test-url.com"
        url = s3_provider.get_url("remote/path.txt")
        assert url == "http://test-url.com"
        mock_boto.generate_presigned_url.assert_called_once()
