"""
Synthetic equity curve generator for StrategyDNA training data.

Generates labeled equity curves from known strategy families with
configurable parameters and market conditions.
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass, field
from typing import Literal


StrategyType = Literal[
    "trend_following", "mean_reversion", "martingale", "grid",
    "scalping", "momentum", "breakout", "volatility_harvesting", "unknown"
]


@dataclass
class SyntheticCurve:
    strategy_type: StrategyType
    equity: np.ndarray
    metadata: dict = field(default_factory=dict)


def generate_trend_following(
    n: int = 252,
    drift: float = 0.0005,
    noise: float = 0.012,
    drawdown_factor: float = 0.15,
    seed: int | None = None,
) -> SyntheticCurve:
    rng = np.random.default_rng(seed)
    regime = rng.choice([-1, 1], size=n, p=[0.35, 0.65])
    returns = regime * drift + rng.normal(0, noise, n)
    equity = 1000 * np.cumprod(1 + returns)
    return SyntheticCurve("trend_following", equity, {"drift": drift, "noise": noise})


def generate_mean_reversion(
    n: int = 252,
    mean_level: float = 1000.0,
    reversion_speed: float = 0.05,
    noise: float = 0.008,
    seed: int | None = None,
) -> SyntheticCurve:
    rng = np.random.default_rng(seed)
    equity = np.zeros(n)
    equity[0] = mean_level
    for i in range(1, n):
        deviation = equity[i - 1] - mean_level
        equity[i] = equity[i - 1] - reversion_speed * deviation + rng.normal(0, noise * mean_level)
    return SyntheticCurve("mean_reversion", equity, {"reversion_speed": reversion_speed})


def generate_martingale(
    n: int = 252,
    base_win_prob: float = 0.55,
    base_return: float = 0.005,
    lot_multiplier: float = 2.0,
    seed: int | None = None,
) -> SyntheticCurve:
    """High win rate, negative skew, catastrophic drawdown potential."""
    rng = np.random.default_rng(seed)
    equity = [1000.0]
    current_lot = 1.0
    consecutive_losses = 0

    for _ in range(n):
        win = rng.random() < base_win_prob
        if win:
            equity.append(equity[-1] + base_return * equity[-1] * current_lot)
            current_lot = 1.0
            consecutive_losses = 0
        else:
            equity.append(equity[-1] - base_return * equity[-1] * current_lot)
            consecutive_losses += 1
            current_lot *= lot_multiplier
            current_lot = min(current_lot, 64.0)  # cap before blowup

    return SyntheticCurve("martingale", np.array(equity[:n+1]), {"lot_multiplier": lot_multiplier})


def generate_grid(
    n: int = 252,
    grid_levels: int = 10,
    grid_spacing: float = 0.01,
    noise: float = 0.003,
    seed: int | None = None,
) -> SyntheticCurve:
    """Step-function pattern, low drawdown in ranging markets."""
    rng = np.random.default_rng(seed)
    equity = [1000.0]
    price = 100.0

    for _ in range(n):
        move = rng.normal(0, price * 0.008)
        price += move
        grid_return = grid_spacing * 0.5 * abs(move) / (price * 0.01 + 1e-10)
        grid_return = min(grid_return, grid_spacing)
        equity.append(equity[-1] * (1 + grid_return + rng.normal(0, noise)))

    return SyntheticCurve("grid", np.array(equity[:n+1]), {"grid_levels": grid_levels})


def generate_scalping(
    n: int = 252,
    trades_per_day: int = 50,
    avg_return: float = 0.0002,
    win_rate: float = 0.52,
    seed: int | None = None,
) -> SyntheticCurve:
    """High frequency, small returns, linear growth with variance."""
    rng = np.random.default_rng(seed)
    total_trades = n * trades_per_day
    outcomes = rng.random(total_trades)
    returns = np.where(outcomes < win_rate, avg_return, -avg_return * 0.9)
    equity_all = 1000 * np.cumprod(1 + returns)
    indices = np.linspace(0, len(equity_all) - 1, n).astype(int)
    return SyntheticCurve("scalping", equity_all[indices], {"trades_per_day": trades_per_day})


def generate_momentum(
    n: int = 252,
    lookback: int = 20,
    noise: float = 0.015,
    seed: int | None = None,
) -> SyntheticCurve:
    rng = np.random.default_rng(seed)
    underlying = np.cumprod(1 + rng.normal(0.0003, 0.012, n + lookback))
    equity = [1000.0]
    for i in range(lookback, n + lookback):
        signal = (underlying[i] / underlying[i - lookback]) - 1
        daily_return = signal * 0.5 + rng.normal(0, noise)
        equity.append(equity[-1] * (1 + daily_return))
    return SyntheticCurve("momentum", np.array(equity[:n]), {"lookback": lookback})


def generate_dataset(
    samples_per_class: int = 100,
    n_bars: int = 252,
    seed: int = 42,
) -> tuple[list[np.ndarray], list[str]]:
    """Generate a balanced labeled dataset for classifier training."""
    rng = np.random.default_rng(seed)
    generators = {
        "trend_following": generate_trend_following,
        "mean_reversion": generate_mean_reversion,
        "martingale": generate_martingale,
        "grid": generate_grid,
        "scalping": generate_scalping,
        "momentum": generate_momentum,
    }

    curves, labels = [], []
    for strategy_type, gen_fn in generators.items():
        for i in range(samples_per_class):
            curve = gen_fn(n=n_bars, seed=rng.integers(0, 99999))
            curves.append(curve.equity)
            labels.append(strategy_type)

    return curves, labels


if __name__ == "__main__":
    import sys
    curves, labels = generate_dataset(samples_per_class=10)
    print(f"Generated {len(curves)} synthetic curves across {len(set(labels))} strategy types")
    for label in sorted(set(labels)):
        subset = [c for c, l in zip(curves, labels) if l == label]
        means = [c[-1] / c[0] for c in subset]
        print(f"  {label}: n={len(subset)}, avg_total_return={sum(means)/len(means):.2f}x")
