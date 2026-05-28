import numpy as np
import pytest

from app.pipeline.ml.feature_extractors.curve_features import extract_curve_features
from app.pipeline.ml.feature_extractors.behavioral_features import extract_behavioral_features


def _make_trend(n=252, drift=0.001, noise=0.01, seed=42):
    rng = np.random.default_rng(seed)
    returns = drift + rng.normal(0, noise, n)
    return 1000 * np.cumprod(1 + returns)


def _make_smooth(n=252):
    return np.linspace(1000, 2000, n)


class TestCurveFeatures:
    def test_returns_expected_keys(self):
        equity = _make_trend()
        feats = extract_curve_features(equity)
        assert "sharpe_ratio" in feats
        assert "max_drawdown" in feats
        assert "smoothness_score" in feats
        assert "equity_hurst" in feats

    def test_smooth_curve_has_high_smoothness(self):
        equity = _make_smooth()
        feats = extract_curve_features(equity)
        assert feats["smoothness_score"] > 0.98

    def test_realistic_curve_has_lower_smoothness(self):
        equity = _make_trend(noise=0.02)
        feats = extract_curve_features(equity)
        assert feats["smoothness_score"] < 0.95

    def test_sharpe_is_finite(self):
        equity = _make_trend()
        feats = extract_curve_features(equity)
        assert np.isfinite(feats["sharpe_ratio"])

    def test_max_drawdown_is_nonpositive(self):
        equity = _make_trend()
        feats = extract_curve_features(equity)
        assert feats["max_drawdown"] <= 0

    def test_empty_series_returns_zeros(self):
        feats = extract_curve_features(np.array([100.0, 105.0]))
        assert all(v == 0.0 for v in feats.values())


class TestBehavioralFeatures:
    def test_returns_expected_keys(self):
        equity = _make_trend()
        feats = extract_behavioral_features(equity)
        assert "step_pattern_score" in feats
        assert "mean_reversion_score" in feats
        assert "trend_dependency" in feats

    def test_trending_equity_has_high_trend_dependency(self):
        equity = np.linspace(1000, 2000, 252)
        feats = extract_behavioral_features(equity)
        assert feats["trend_dependency"] > 0.9
