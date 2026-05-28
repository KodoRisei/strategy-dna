from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class ArtifactType(StrEnum):
    EQUITY_CURVE_IMAGE = "equity_curve_image"
    CSV_TIMESERIES = "csv_timeseries"
    MT4_STATEMENT = "mt4_statement"
    TRADINGVIEW_SCREENSHOT = "tradingview_screenshot"
    BACKTEST_SCREENSHOT = "backtest_screenshot"
    UNKNOWN = "unknown"


class UploadStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Artifact:
    id: UUID
    analysis_id: UUID
    file_type: ArtifactType
    original_filename: str
    storage_key: str
    file_size_bytes: int
    mime_type: str
    upload_status: UploadStatus
    created_at: datetime
