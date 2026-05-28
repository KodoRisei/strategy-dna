"""Behavioral pattern features derived from equity curve shape."""
import numpy as np


def extract_behavioral_features(equity: np.ndarray) -> dict:
    if len(equity) < 10:
        return {k: 0.0 for k in _BEHAVIORAL_KEYS}

    returns = np.diff(equity) / (np.abs(equity[:-1]) + 1e-10)
    result = {}

    # Monotonicity: fraction of time in new highs
    running_max = np.maximum.accumulate(equity)
    result["time_at_high_ratio"] = float(np.mean(equity >= running_max * 0.999))

    # Step pattern detection (grid trading signature)
    result["step_pattern_score"] = float(_step_pattern(equity))

    # Spike frequency (sudden large moves)
    std = np.std(returns)
    spikes = np.abs(returns) > 3 * std
    result["spike_frequency"] = float(np.mean(spikes))

    # Return clustering (temporal autocorrelation of absolute returns)
    abs_ret = np.abs(returns)
    if len(abs_ret) > 5:
        result["return_clustering"] = float(
            np.corrcoef(abs_ret[:-1], abs_ret[1:])[0, 1]
        )
    else:
        result["return_clustering"] = 0.0

    # Loss clustering (consecutive losses)
    loss_mask = returns < 0
    result["loss_clustering"] = float(_cluster_score(loss_mask))

    # Gain clustering
    gain_mask = returns > 0
    result["gain_clustering"] = float(_cluster_score(gain_mask))

    # Regime change detection: variance of rolling variance
    if len(returns) >= 40:
        roll_var = np.array([
            np.var(returns[i:i+20]) for i in range(len(returns) - 19)
        ])
        result["regime_fragility"] = float(np.std(roll_var) / (np.mean(roll_var) + 1e-10))
    else:
        result["regime_fragility"] = 0.0

    # Trend dependency: correlation between equity and time
    x = np.arange(len(equity), dtype=float)
    result["trend_dependency"] = float(abs(np.corrcoef(x, equity)[0, 1]))

    # Volatility clustering (ARCH effect proxy)
    if len(returns) > 20:
        ret_sq = returns ** 2
        result["volatility_clustering"] = float(
            np.corrcoef(ret_sq[:-1], ret_sq[1:])[0, 1]
        )
    else:
        result["volatility_clustering"] = 0.0

    # Mean-reversion score: negative autocorrelation of returns
    if len(returns) > 5:
        lag1 = np.corrcoef(returns[:-1], returns[1:])[0, 1]
        result["mean_reversion_score"] = float(max(0.0, -lag1))
    else:
        result["mean_reversion_score"] = 0.0

    return result


_BEHAVIORAL_KEYS = [
    "time_at_high_ratio", "step_pattern_score", "spike_frequency",
    "return_clustering", "loss_clustering", "gain_clustering",
    "regime_fragility", "trend_dependency", "volatility_clustering",
    "mean_reversion_score",
]


def _step_pattern(equity: np.ndarray) -> float:
    """Detect step-function patterns characteristic of grid trading."""
    diffs = np.diff(equity)
    near_zero = np.abs(diffs) < np.std(diffs) * 0.1
    return float(np.mean(near_zero))


def _cluster_score(mask: np.ndarray) -> float:
    """Measure how clustered True values are in a boolean mask."""
    if not mask.any():
        return 0.0
    transitions = np.sum(np.diff(mask.astype(int)) != 0)
    expected_transitions = 2 * np.mean(mask) * (1 - np.mean(mask)) * len(mask)
    return float(1.0 - transitions / (expected_transitions + 1e-10))
