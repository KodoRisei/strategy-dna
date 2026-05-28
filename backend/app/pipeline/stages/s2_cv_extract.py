"""
Stage 2 — Computer Vision Extraction.

For image artifacts: uses OpenCV for preprocessing and chart region detection,
Tesseract OCR for axis label extraction.
For CSV artifacts: parses directly with pandas, skips CV work.
"""
import io
import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class CVExtractStage:
    name = "s2_cv_extract"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if ctx.raw_bytes is None:
            logger.warning("cv_extract_skip_no_bytes", analysis_id=str(ctx.analysis_id))
            return ctx

        artifact_type = ctx.primary_artifact_type or "unknown"

        if artifact_type == "csv_timeseries":
            ctx = await _parse_csv(ctx)
        elif artifact_type == "mt4_statement":
            ctx = await _parse_mt4(ctx)
        else:
            ctx = await _extract_image(ctx)

        return ctx


async def _extract_image(ctx: PipelineContext) -> PipelineContext:
    try:
        import cv2
        import numpy as np
        import pytesseract
        from PIL import Image

        # Decode image
        nparr = np.frombuffer(ctx.raw_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("OpenCV could not decode image")

        # Preprocessing: denoise + adaptive threshold for OCR
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, h=10)

        # OCR on full image for text extraction
        pil_img = Image.fromarray(denoised)
        text = pytesseract.image_to_string(pil_img, config="--psm 11")
        ctx.extracted_text = text

        # Detect chart region (largest contour in the center of the image)
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        h, w = img.shape[:2]
        center_region = [c for c in contours if _is_chart_region(c, h, w)]

        if center_region:
            largest = max(center_region, key=cv2.contourArea)
            x, y, cw, ch = cv2.boundingRect(largest)
            ctx.chart_region_pixels = img[y:y+ch, x:x+cw]
        else:
            # Use full image as chart region
            ctx.chart_region_pixels = img

        # Parse axis values from OCR text
        ctx.axis_values = _parse_axis_values(text)

        logger.info(
            "cv_extract_complete",
            text_chars=len(text),
            axis_values_found=len(ctx.axis_values),
            analysis_id=str(ctx.analysis_id),
        )
    except ImportError:
        logger.warning("cv_libraries_unavailable", analysis_id=str(ctx.analysis_id))
        ctx.errors["s2_cv_extract"] = "OpenCV/Tesseract not available"
    except Exception as exc:
        logger.error("cv_extract_error", error=str(exc), analysis_id=str(ctx.analysis_id))
        ctx.errors["s2_cv_extract"] = str(exc)

    return ctx


async def _parse_csv(ctx: PipelineContext) -> PipelineContext:
    import pandas as pd

    try:
        df = pd.read_csv(io.BytesIO(ctx.raw_bytes))
        # Try to find equity/balance column
        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        ctx.extracted_text = f"CSV columns: {', '.join(df.columns.tolist())}"
        ctx.axis_values = {
            "columns": df.columns.tolist(),
            "numeric_columns": numeric_cols,
            "rows": len(df),
            "csv_data": df.to_dict(orient="records"),
        }
        logger.info("csv_parse_complete", rows=len(df), analysis_id=str(ctx.analysis_id))
    except Exception as exc:
        ctx.errors["s2_cv_extract"] = f"CSV parse error: {exc}"

    return ctx


async def _parse_mt4(ctx: PipelineContext) -> PipelineContext:
    from bs4 import BeautifulSoup

    try:
        soup = BeautifulSoup(ctx.raw_bytes, "html.parser")
        ctx.extracted_text = soup.get_text(separator=" ")
        # MT4 HTML parsing will be expanded in Phase 2
        ctx.axis_values = {"source": "mt4_html", "text_length": len(ctx.extracted_text)}
    except Exception as exc:
        ctx.errors["s2_cv_extract"] = f"MT4 parse error: {exc}"

    return ctx


def _is_chart_region(contour, img_h: int, img_w: int) -> bool:
    x, y, w, h = _bbox(contour)
    import cv2
    area = cv2.contourArea(contour)
    # Must be reasonably large and roughly centered
    return (
        area > (img_h * img_w * 0.05)
        and w > img_w * 0.3
        and h > img_h * 0.2
    )


def _bbox(contour):
    import cv2
    return cv2.boundingRect(contour)


def _parse_axis_values(text: str) -> dict:
    import re

    values: dict = {"y_numbers": [], "x_dates": []}

    # Extract floating point numbers (potential axis values)
    numbers = re.findall(r"-?\d+(?:[.,]\d+)?(?:[.,]\d+)?", text)
    values["y_numbers"] = [float(n.replace(",", "")) for n in numbers[:50] if n]

    # Extract date-like patterns
    dates = re.findall(
        r"\b(?:\d{4}[-/]\d{2}[-/]\d{2}|\d{2}[-/]\d{2}[-/]\d{4}|"
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})\b",
        text,
        re.IGNORECASE,
    )
    values["x_dates"] = dates[:20]

    return values
