import uuid
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings


class S3Storage:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self._bucket = settings.AWS_S3_BUCKET

    async def save(self, content: bytes, filename: str, prefix: str = "") -> str:
        unique_id = uuid.uuid4().hex
        safe_name = Path(filename).name
        key = f"{prefix}/{unique_id}_{safe_name}" if prefix else f"{unique_id}_{safe_name}"
        self._client.put_object(Bucket=self._bucket, Key=key, Body=content)
        return key

    async def load(self, key: str) -> bytes:
        response = self._client.get_object(Bucket=self._bucket, Key=key)
        return response["Body"].read()

    async def delete(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=key)

    def url(self, key: str) -> str:
        return f"https://{self._bucket}.s3.amazonaws.com/{key}"


def get_storage():
    settings = get_settings()
    if settings.LOCAL_STORAGE:
        from app.infrastructure.storage.local_storage import get_local_storage
        return get_local_storage()
    return S3Storage()
