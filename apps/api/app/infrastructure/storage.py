from abc import ABC, abstractmethod
from io import BytesIO
from pathlib import Path

from app.core.config import get_settings


class ObjectStorage(ABC):
    @abstractmethod
    def save_bytes(self, key: str, data: bytes) -> str:
        """Persist data and return the storage path/key it was saved under."""

    @abstractmethod
    def read_bytes(self, key: str) -> bytes:
        """Read back the bytes previously saved under key."""


class LocalObjectStorage(ObjectStorage):
    def __init__(self, base_path: str) -> None:
        self._base_path = Path(base_path)
        self._base_path.mkdir(parents=True, exist_ok=True)

    def save_bytes(self, key: str, data: bytes) -> str:
        full_path = self._base_path / key
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(data)
        return str(full_path)

    def read_bytes(self, key: str) -> bytes:
        full_path = self._base_path / key
        return full_path.read_bytes()


class MinioObjectStorage(ObjectStorage):
    def __init__(self, endpoint: str, access_key: str, secret_key: str, bucket: str, secure: bool) -> None:
        from minio import Minio

        self._bucket = bucket
        self._client = Minio(
            endpoint, access_key=access_key, secret_key=secret_key, secure=secure
        )
        if not self._client.bucket_exists(bucket):
            self._client.make_bucket(bucket)

    def save_bytes(self, key: str, data: bytes) -> str:
        self._client.put_object(self._bucket, key, BytesIO(data), length=len(data))
        return f"s3://{self._bucket}/{key}"

    def read_bytes(self, key: str) -> bytes:
        response = self._client.get_object(self._bucket, key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()


_storage_instance: ObjectStorage | None = None


def get_storage() -> ObjectStorage:
    global _storage_instance
    if _storage_instance is not None:
        return _storage_instance

    settings = get_settings()
    if settings.storage_backend == "minio":
        _storage_instance = MinioObjectStorage(
            settings.minio_endpoint,
            settings.minio_access_key,
            settings.minio_secret_key,
            settings.minio_bucket,
            settings.minio_secure,
        )
    else:
        _storage_instance = LocalObjectStorage(settings.storage_local_path)

    return _storage_instance
