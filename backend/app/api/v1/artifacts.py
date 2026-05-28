import uuid

import structlog
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.dependencies import ArtifactRepo, AnalysisRepo
from app.infrastructure.storage.s3_client import get_storage

router = APIRouter(prefix="/v1/artifacts", tags=["artifacts"])
logger = structlog.get_logger(__name__)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp",
    "text/csv", "application/csv", "text/plain", "text/html",
    "application/octet-stream",
}


class UploadResponse(BaseModel):
    artifact_id: str
    file_type: str
    file_size_bytes: int


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_artifact(
    file: UploadFile,
    analysis_id: str,
    artifact_repo: ArtifactRepo,
) -> UploadResponse:
    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds 50MB limit")

    mime = file.content_type or "application/octet-stream"

    storage = get_storage()
    key = await storage.save(
        content, file.filename or "upload", prefix=f"analyses/{analysis_id}"
    )

    # Detect file type from content
    file_type = _detect_file_type(content, file.filename or "", mime)

    artifact = await artifact_repo.create(
        analysis_id=uuid.UUID(analysis_id),
        file_type=file_type,
        original_filename=file.filename or "unknown",
        storage_key=key,
        file_size_bytes=len(content),
        mime_type=mime,
    )

    logger.info(
        "artifact_uploaded",
        artifact_id=str(artifact.id),
        file_type=file_type,
        size=len(content),
    )

    return UploadResponse(
        artifact_id=str(artifact.id),
        file_type=file_type,
        file_size_bytes=len(content),
    )


def _detect_file_type(data: bytes, filename: str, mime: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if mime.startswith("image/") or ext in ("png", "jpg", "jpeg", "gif", "webp", "bmp"):
        name_lower = filename.lower()
        if "tradingview" in name_lower or "tv_" in name_lower:
            return "tradingview_screenshot"
        if "mt4" in name_lower or "metatrader" in name_lower:
            return "mt4_statement"
        if "backtest" in name_lower:
            return "backtest_screenshot"
        return "equity_curve_image"

    if mime in ("text/csv", "application/csv") or ext == "csv":
        return "csv_timeseries"

    if ext in ("html", "htm") or b"<html" in data[:200].lower():
        return "mt4_statement"

    return "unknown"
