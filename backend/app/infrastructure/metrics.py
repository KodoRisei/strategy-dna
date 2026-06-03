"""Prometheus metrics definitions — import and use anywhere in the app."""
try:
    from prometheus_client import Counter, Histogram, Gauge
except ImportError:
    # Stub no-ops when prometheus_client is not installed
    class _Noop:
        def __call__(self, *a, **kw): return self
        def inc(self, *a, **kw): pass
        def dec(self, *a, **kw): pass
        def observe(self, *a, **kw): pass
        def labels(self, *a, **kw): return self
    def Counter(*a, **kw): return _Noop()   # type: ignore[misc]
    def Histogram(*a, **kw): return _Noop()  # type: ignore[misc]
    def Gauge(*a, **kw): return _Noop()      # type: ignore[misc]

analyses_total = Counter(
    "sdna_analyses_total",
    "Total analyses created",
)

analyses_completed = Counter(
    "sdna_analyses_completed_total",
    "Total analyses completed successfully",
)

analyses_failed = Counter(
    "sdna_analyses_failed_total",
    "Total analyses that failed",
)

pipeline_stage_duration = Histogram(
    "sdna_pipeline_stage_duration_seconds",
    "Duration of each pipeline stage",
    labelnames=["stage"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
)

active_workers = Gauge(
    "sdna_active_workers",
    "Number of pipeline jobs currently running",
)

classification_predictions = Counter(
    "sdna_classification_predictions_total",
    "Strategy classification predictions",
    labelnames=["strategy_type"],
)

fraud_signals_detected = Counter(
    "sdna_fraud_signals_detected_total",
    "Fraud/anomaly signals detected",
    labelnames=["anomaly_type", "severity"],
)
