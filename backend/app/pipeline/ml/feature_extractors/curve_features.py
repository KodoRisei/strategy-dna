"""Statistical and shape features from an equity curve time series."""
import numpy as np


def extract_curve_features(equity: np.ndarray) -> dict:
    if len(equity) < 5:
        return _empty_features()

    equity = np.asarray(equity, dtype=float)
    returns = np.diff(equity) / (np.abs(equity[:-1]) + 1e-10)

    result = {}

    # Basic return statistics
    result["returns_mean"] = float(np.mean(returns))
    result["returns_std"] = float(np.std(returns))
    result["returns_skew"] = float(_safe_skew(returns))
    result["returns_kurt"] = float(_safe_kurt(returns))

    # Risk-adjusted ratios (annualized assuming daily bars)
    trading_days = 252
    ann_factor = np.sqrt(trading_days)
    result["sharpe_ratio"] = float(
        result["returns_mean"] / (result["returns_std"] + 1e-10) * ann_factor
    )
    downside = returns[returns < 0]
    downside_std = np.std(downside) if len(downside) > 0 else 1e-10
    result["sortino_ratio"] = float(result["returns_mean"] / downside_std * ann_factor)
    result["annualized_vol"] = float(result["returns_std"] * ann_factor)

    # Drawdown analysis
    running_max = np.maximum.accumulate(equity)
    drawdown = (equity - running_max) / (running_max + 1e-10)
    result["max_drawdown"] = float(np.min(drawdown))
    result["avg_drawdown"] = float(np.mean(drawdown[drawdown < 0]) if any(drawdown < 0) else 0.0)

    # Drawdown duration
    in_dd = drawdown < -0.001
    result["max_drawdown_duration"] = float(_max_run_length(in_dd))

    # Return metrics
    result["total_return"] = float((equity[-1] - equity[0]) / (equity[0] + 1e-10))
    n_years = max(len(equity) / trading_days, 1 / 252)
    result["cagr"] = float((1 + result["total_return"]) ** (1 / n_years) - 1)

    calmar_denom = abs(result["max_drawdown"])
    result["calmar_ratio"] = float(result["cagr"] / calmar_denom if calmar_denom > 0 else 0.0)

    # Shape / smoothness
    result["smoothness_score"] = float(_smoothness(equity))
    result["equity_r_squared"] = float(_r_squared(equity))
    result["equity_entropy"] = float(_entropy(returns))
    result["equity_hurst"] = float(_hurst(equity))

    # Autocorrelation
    result["autocorr_lag1"] = float(_autocorr(returns, 1))
    result["autocorr_lag5"] = float(_autocorr(returns, 5))

    # Win/loss statistics
    result["positive_return_ratio"] = float(np.mean(returns > 0))
    gains = returns[returns > 0]
    losses = returns[returns < 0]
    avg_gain = np.mean(gains) if len(gains) > 0 else 0.0
    avg_loss = abs(np.mean(losses)) if len(losses) > 0 else 1e-10
    result["gain_loss_ratio"] = float(avg_gain / avg_loss)
    result["tail_ratio"] = float(_tail_ratio(returns))

    # Streak analysis
    streaks = _compute_streaks(returns)
    result["streak_max_win"] = float(streaks["max_win"])
    result["streak_max_loss"] = float(streaks["max_loss"])
    result["streak_avg_win"] = float(streaks["avg_win"])
    result["streak_avg_loss"] = float(streaks["avg_loss"])

    # Rolling statistics
    if len(returns) >= 20:
        roll_sharpe = _rolling_sharpe(returns, window=20)
        result["rolling_sharpe_std"] = float(np.std(roll_sharpe))
        roll_vol = np.array([np.std(returns[i:i+20]) for i in range(len(returns) - 19)])
        result["rolling_vol_std"] = float(np.std(roll_vol))
    else:
        result["rolling_sharpe_std"] = 0.0
        result["rolling_vol_std"] = 0.0

    # Recovery speed
    recovery = _recovery_speeds(equity)
    result["recovery_speed_mean"] = float(np.mean(recovery) if recovery else 0.0)
    result["recovery_speed_std"] = float(np.std(recovery) if recovery else 0.0)
    result["drawdown_convexity"] = float(_drawdown_convexity(drawdown))

    return result


def _empty_features() -> dict:
    keys = [
        "returns_mean", "returns_std", "returns_skew", "returns_kurt",
        "sharpe_ratio", "sortino_ratio", "annualized_vol", "calmar_ratio",
        "max_drawdown", "avg_drawdown", "max_drawdown_duration",
        "total_return", "cagr", "smoothness_score", "equity_r_squared",
        "equity_entropy", "equity_hurst", "autocorr_lag1", "autocorr_lag5",
        "positive_return_ratio", "gain_loss_ratio", "tail_ratio",
        "streak_max_win", "streak_max_loss", "streak_avg_win", "streak_avg_loss",
        "rolling_sharpe_std", "rolling_vol_std",
        "recovery_speed_mean", "recovery_speed_std", "drawdown_convexity",
    ]
    return {k: 0.0 for k in keys}


def _safe_skew(arr: np.ndarray) -> float:
    from scipy.stats import skew
    return float(skew(arr)) if len(arr) > 2 else 0.0


def _safe_kurt(arr: np.ndarray) -> float:
    from scipy.stats import kurtosis
    return float(kurtosis(arr)) if len(arr) > 3 else 0.0


def _smoothness(equity: np.ndarray) -> float:
    """1.0 = perfectly smooth (straight line), 0.0 = completely random."""
    if len(equity) < 3:
        return 0.0
    from scipy.stats import pearsonr
    x = np.arange(len(equity))
    r, _ = pearsonr(x, equity)
    return float(abs(r))


def _r_squared(equity: np.ndarray) -> float:
    x = np.arange(len(equity), dtype=float)
    coeffs = np.polyfit(x, equity, 1)
    fitted = np.polyval(coeffs, x)
    ss_res = np.sum((equity - fitted) ** 2)
    ss_tot = np.sum((equity - np.mean(equity)) ** 2)
    return float(1 - ss_res / (ss_tot + 1e-10))


def _entropy(returns: np.ndarray) -> float:
    from scipy.stats import entropy as scipy_entropy
    hist, _ = np.histogram(returns, bins=20, density=True)
    hist = hist + 1e-10
    hist = hist / hist.sum()
    return float(scipy_entropy(hist))


def _hurst(equity: np.ndarray, max_lag: int = 20) -> float:
    """Hurst exponent approximation via R/S analysis."""
    if len(equity) < max_lag * 2:
        return 0.5
    lags = range(2, min(max_lag, len(equity) // 2))
    tau = []
    for lag in lags:
        tau.append(np.std(np.subtract(equity[lag:], equity[:-lag])))
    if len(tau) < 2:
        return 0.5
    poly = np.polyfit(np.log(list(lags)), np.log(tau), 1)
    return float(poly[0])


def _autocorr(returns: np.ndarray, lag: int) -> float:
    if len(returns) <= lag:
        return 0.0
    return float(np.corrcoef(returns[:-lag], returns[lag:])[0, 1])


def _max_run_length(mask: np.ndarray) -> int:
    max_run, current = 0, 0
    for v in mask:
        if v:
            current += 1
            max_run = max(max_run, current)
        else:
            current = 0
    return max_run


def _tail_ratio(returns: np.ndarray) -> float:
    if len(returns) < 10:
        return 1.0
    p95 = float(np.percentile(returns, 95))
    p5 = abs(float(np.percentile(returns, 5)))
    return p95 / (p5 + 1e-10)


def _compute_streaks(returns: np.ndarray) -> dict:
    win_streaks, loss_streaks = [], []
    current_streak, current_type = 0, None

    for r in returns:
        t = "win" if r > 0 else "loss"
        if t == current_type:
            current_streak += 1
        else:
            if current_type == "win":
                win_streaks.append(current_streak)
            elif current_type == "loss":
                loss_streaks.append(current_streak)
            current_streak = 1
            current_type = t

    if current_type == "win":
        win_streaks.append(current_streak)
    elif current_type == "loss":
        loss_streaks.append(current_streak)

    return {
        "max_win": max(win_streaks) if win_streaks else 0,
        "max_loss": max(loss_streaks) if loss_streaks else 0,
        "avg_win": np.mean(win_streaks) if win_streaks else 0.0,
        "avg_loss": np.mean(loss_streaks) if loss_streaks else 0.0,
    }


def _rolling_sharpe(returns: np.ndarray, window: int) -> np.ndarray:
    n = len(returns) - window + 1
    result = np.zeros(n)
    for i in range(n):
        w = returns[i:i+window]
        result[i] = np.mean(w) / (np.std(w) + 1e-10)
    return result


def _recovery_speeds(equity: np.ndarray) -> list[float]:
    running_max = np.maximum.accumulate(equity)
    in_drawdown = equity < running_max
    speeds = []
    dd_start = None

    for i, is_dd in enumerate(in_drawdown):
        if is_dd and dd_start is None:
            dd_start = i
        elif not is_dd and dd_start is not None:
            duration = i - dd_start
            if duration > 0:
                speeds.append(1.0 / duration)
            dd_start = None

    return speeds


def _drawdown_convexity(drawdown: np.ndarray) -> float:
    if len(drawdown) < 3:
        return 0.0
    diff2 = np.diff(drawdown, n=2)
    return float(np.mean(diff2))
