"""
Stage 3 — Time Series Reconstruction.

Converts extracted chart pixel data → normalized time series array.
For CSV inputs, uses the pre-parsed data from stage 2 directly.
"""
import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)


class TSReconstructStage:
    name = "s3_ts_reconstruct"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if ctx.primary_artifact_type == "csv_timeseries":
            ctx = _reconstruct_from_csv(ctx)
        elif ctx.chart_region_pixels is not None:
            ctx = _reconstruct_from_image(ctx)
        else:
            ctx.errors["s3_ts_reconstruct"] = "No chart data available for reconstruction"
            ctx.reconstruction_confidence = 0.0

        return ctx


def _reconstruct_from_csv(ctx: PipelineContext) -> PipelineContext:
    try:
        import numpy as np

        csv_data = ctx.axis_values.get("csv_data", [])
        if not csv_data:
            ctx.reconstruction_confidence = 0.0
            return ctx

        import pandas as pd
        df = pd.DataFrame(csv_data)

        # Heuristic: find the equity/balance column
        equity_col = _find_equity_column(df)
        time_col = _find_time_column(df)

        if equity_col is None:
            ctx.errors["s3_ts_reconstruct"] = "Could not identify equity column"
            ctx.reconstruction_confidence = 0.2
            return ctx

        series = []
        for i, row in df.iterrows():
            timestamp = str(row[time_col]) if time_col else str(i)
            equity = float(row[equity_col])
            series.append({"timestamp": timestamp, "equity": equity, "confidence": 0.95})

        ctx.reconstructed_series = series
        ctx.reconstruction_confidence = 0.9
        logger.info(
            "ts_reconstruct_csv",
            points=len(series),
            analysis_id=str(ctx.analysis_id),
        )
    except Exception as exc:
        ctx.errors["s3_ts_reconstruct"] = str(exc)
        ctx.reconstruction_confidence = 0.0

    return ctx


def _reconstruct_from_image(ctx: PipelineContext) -> PipelineContext:
    try:
        import cv2
        import numpy as np

        img = ctx.chart_region_pixels
        if img is None:
            return ctx

        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img

        # Detect the dominant colored line (equity curve)
        # Strategy: find the line with highest edge density in a horizontal scan
        edges = cv2.Canny(gray, 50, 150)

        # For each x column, find the y position of the equity curve
        curve_y = []
        for x in range(w):
            col = edges[:, x]
            edge_rows = np.where(col > 0)[0]
            if len(edge_rows) > 0:
                # Take the median to avoid noise
                curve_y.append(int(np.median(edge_rows)))
            else:
                curve_y.append(None)

        # Fill gaps with linear interpolation
        curve_y = _interpolate_gaps(curve_y)

        # Map pixel y → equity value using axis bounds
        y_nums = ctx.axis_values.get("y_numbers", [])
        if len(y_nums) >= 2:
            y_min = min(y_nums[:10])
            y_max = max(y_nums[:10])
        else:
            y_min, y_max = 0.0, 1.0

        series = []
        for x_idx, y_px in enumerate(curve_y):
            if y_px is not None:
                # Invert y (pixel 0 = top = max value)
                equity = y_max - (y_px / h) * (y_max - y_min)
                timestamp = f"t{x_idx:04d}"
                conf = 0.6  # moderate confidence for image reconstruction
                series.append({"timestamp": timestamp, "equity": equity, "confidence": conf})

        # Downsample to max 500 points
        if len(series) > 500:
            step = len(series) // 500
            series = series[::step]

        ctx.reconstructed_series = series
        ctx.reconstruction_confidence = 0.6 if series else 0.1

        logger.info(
            "ts_reconstruct_image",
            points=len(series),
            analysis_id=str(ctx.analysis_id),
        )
    except Exception as exc:
        ctx.errors["s3_ts_reconstruct"] = str(exc)
        ctx.reconstruction_confidence = 0.0

    return ctx


def _find_equity_column(df) -> str | None:
    import pandas as pd
    equity_keywords = ["equity", "balance", "nav", "value", "pnl", "profit", "close", "price"]
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if not numeric_cols:
        return None
    for kw in equity_keywords:
        for col in numeric_cols:
            if kw in col.lower():
                return col
    # Fallback: use the first numeric column
    return numeric_cols[0]


def _find_time_column(df) -> str | None:
    time_keywords = ["time", "date", "timestamp", "datetime", "period", "bar"]
    for kw in time_keywords:
        for col in df.columns:
            if kw in col.lower():
                return col
    return None


def _interpolate_gaps(values: list) -> list:
    import numpy as np
    arr = np.array([v if v is not None else np.nan for v in values], dtype=float)
    nans = np.isnan(arr)
    if nans.all():
        return [0] * len(values)
    indices = np.arange(len(arr))
    arr[nans] = np.interp(indices[nans], indices[~nans], arr[~nans])
    return arr.tolist()
