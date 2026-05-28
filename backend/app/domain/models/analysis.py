from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Analysis:
    id: UUID
    user_id: UUID
    status: AnalysisStatus
    stage: str | None
    stage_progress: int  # 0-100
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None
