import uuid
from pathlib import Path

import aiofiles

from app.config import get_settings


class LocalStorage:
    def __init__(self) -> None:
        self._base = Path(get_settings().STORAGE_BASE_PATH)
        self._base.mkdir(parents=True, exist_ok=True)

    def _key_to_path(self, key: str) -> Path:
        return self._base / key

    async def save(self, content: bytes, filename: str, prefix: str = "") -> str:
        unique_id = uuid.uuid4().hex
        safe_name = Path(filename).name
        key = f"{prefix}/{unique_id}_{safe_name}" if prefix else f"{unique_id}_{safe_name}"
        dest = self._base / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(dest, "wb") as f:
            await f.write(content)
        return key

    async def load(self, key: str) -> bytes:
        path = self._key_to_path(key)
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def delete(self, key: str) -> None:
        path = self._key_to_path(key)
        if path.exists():
            path.unlink()

    def url(self, key: str) -> str:
        return f"/uploads/{key}"


_instance: LocalStorage | None = None


def get_local_storage() -> LocalStorage:
    global _instance
    if _instance is None:
        _instance = LocalStorage()
    return _instance
