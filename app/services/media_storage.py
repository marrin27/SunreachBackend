from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from app.core.config import get_settings

settings = get_settings()


class MediaStorage(ABC):
    """Storage adapter contract.

    Object keys are storage-relative identifiers; adapters map them to local
    paths or remote objects and resolve a client-facing URL when requested.
    """

    @abstractmethod
    async def save_file(
        self,
        source_path: str,
        object_key: str,
        content_type: str,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete_file(self, object_key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_url(self, object_key: str) -> str:
        raise NotImplementedError


class LocalMediaStorage(MediaStorage):
    """Serve media files from a local directory through a public API route."""

    def __init__(
        self,
        *,
        root_dir: str,
        public_base_url: str,
        public_route: str,
    ) -> None:
        self.root_dir = Path(root_dir).resolve()
        self.public_base_url = public_base_url.rstrip("/")
        self.public_route = "/" + public_route.strip("/")
        self.root_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(
        self,
        source_path: str,
        object_key: str,
        content_type: str,
    ) -> None:
        destination = self._resolve_object_key(object_key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, destination)

    async def delete_file(self, object_key: str) -> None:
        path = self._resolve_object_key(object_key)

        if path.exists():
            path.unlink()

    async def get_url(self, object_key: str) -> str:
        # Encode path components individually so key hierarchy separators stay
        # as slashes while reserved characters inside a component are escaped.
        encoded_key = "/".join(
            quote(part)
            for part in object_key.split("/")
        )

        return f"{self.public_base_url}{self.public_route}/{encoded_key}"

    def _resolve_object_key(self, object_key: str) -> Path:
        candidate = (self.root_dir / object_key).resolve()

        # Canonicalize first so neither `..` segments nor symlinks can resolve
        # an object key outside the configured media directory.
        if not candidate.is_relative_to(self.root_dir):
            raise ValueError("Invalid media object key.")

        return candidate


class MinioMediaStorage(MediaStorage):
    """Store objects in MinIO and expose them through expiring signed URLs."""

    def __init__(
        self,
        *,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool,
        url_ttl_minutes: int,
    ) -> None:
        try:
            import boto3
            from botocore.client import Config
        except ImportError as exc:
            raise RuntimeError(
                "The minio storage driver requires boto3 to be installed."
            ) from exc

        scheme = "https" if secure else "http"
        self.bucket = bucket
        self.url_ttl = timedelta(minutes=url_ttl_minutes)
        self.client = boto3.client(
            "s3",
            endpoint_url=f"{scheme}://{endpoint}",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4"),
        )

        existing_buckets = {
            bucket_data["Name"]
            for bucket_data in self.client.list_buckets().get("Buckets", [])
        }

        # Provision the configured bucket at adapter construction so uploads
        # do not fail later just because the bucket has not been created.
        if bucket not in existing_buckets:
            self.client.create_bucket(Bucket=bucket)

    async def save_file(
        self,
        source_path: str,
        object_key: str,
        content_type: str,
    ) -> None:
        self.client.upload_file(
            source_path,
            self.bucket,
            object_key,
            ExtraArgs={"ContentType": content_type},
        )

    async def delete_file(self, object_key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=object_key)

    async def get_url(self, object_key: str) -> str:
        # The URL grants temporary read access without making the bucket public.
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": object_key},
            ExpiresIn=int(self.url_ttl.total_seconds()),
        )


@lru_cache
def build_media_storage() -> MediaStorage:
    """Build and reuse one configured adapter per process."""
    storage_driver = settings.storage_driver.strip().lower()

    if storage_driver == "local":
        return LocalMediaStorage(
            root_dir=settings.local_media_dir,
            public_base_url=settings.public_base_url,
            public_route=settings.local_media_route,
        )

    if storage_driver == "minio":
        return MinioMediaStorage(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key.get_secret_value(),
            bucket=settings.minio_bucket,
            secure=settings.minio_secure,
            url_ttl_minutes=settings.media_url_ttl_minutes,
        )

    raise RuntimeError(f"Unsupported media storage driver: {settings.storage_driver}")
