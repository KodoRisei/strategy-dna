import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)

# Magic bytes for supported file types
_MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG": "image/png",
    b"\x47\x49\x46": "image/gif",
    b"RIFF": "image/webp",
    b"BM": "image/bmp",
}


class IngestStage:
    name = "s1_ingest"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.artifact_paths:
            raise ValueError("No artifact paths provided")

        storage = _get_storage()
        primary_path = ctx.artifact_paths[0]
        raw = await storage.load(primary_path)
        ctx.raw_bytes = raw
        ctx.primary_artifact_type = _classify_by_content(raw, primary_path)

        logger.info(
            "ingest_complete",
            artifact_type=ctx.primary_artifact_type,
            size_bytes=len(raw),
            analysis_id=str(ctx.analysis_id),
        )
        return ctx


def _classify_by_content(data: bytes, path: str) -> str:
    for magic, mime in _MAGIC.items():
        if data[:len(magic)] == magic:
            if mime.startswith("image"):
                return _classify_image_type(path)
    # CSV detection
    sample = data[:512].decode("utf-8", errors="ignore")
    if "," in sample and any(c.isdigit() for c in sample[:50]):
        return "csv_timeseries"
    # HTML (MT4 statements)
    if b"<html" in data[:200].lower() or b"<!doctype" in data[:200].lower():
        return "mt4_statement"
    return "unknown"


def _classify_image_type(path: str) -> str:
    lower = path.lower()
    if "tradingview" in lower or "tv_" in lower:
        return "tradingview_screenshot"
    if "mt4" in lower or "metatrader" in lower:
        return "mt4_statement"
    if "backtest" in lower:
        return "backtest_screenshot"
    return "equity_curve_image"


def _get_storage():
    from app.infrastructure.storage.s3_client import get_storage
    return get_storage()
