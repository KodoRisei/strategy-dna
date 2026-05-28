from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class PipelineContext:
    analysis_id: uuid.UUID
    artifact_paths: list[str] = field(default_factory=list)
    artifact_types: list[str] = field(default_factory=list)

    # Stage outputs — populated as pipeline progresses
    raw_bytes: bytes | None = None
    primary_artifact_type: str | None = None

    extracted_text: str | None = None
    axis_values: dict[str, Any] = field(default_factory=dict)
    chart_region_pixels: Any = None  # numpy array

    reconstructed_series: list[dict[str, Any]] = field(default_factory=list)
    reconstruction_confidence: float = 0.0

    feature_vector: list[float] = field(default_factory=list)
    computed_metrics: dict[str, Any] = field(default_factory=dict)

    strategy_classification: dict[str, Any] = field(default_factory=dict)
    classification_confidence: float = 0.0

    fraud_signals: list[dict[str, Any]] = field(default_factory=list)
    anomaly_score: float = 0.0
    is_suspicious: bool = False

    embedding: list[float] = field(default_factory=list)

    ai_explanation: str | None = None

    overall_confidence: float = 0.0
    errors: dict[str, str] = field(default_factory=dict)


class PipelineStage(Protocol):
    name: str

    async def run(self, ctx: PipelineContext) -> PipelineContext: ...
