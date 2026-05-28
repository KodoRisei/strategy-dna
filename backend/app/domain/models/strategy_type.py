from enum import StrEnum


class StrategyType(StrEnum):
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    MARTINGALE = "martingale"
    GRID = "grid"
    SCALPING = "scalping"
    STATISTICAL_ARBITRAGE = "statistical_arbitrage"
    BREAKOUT = "breakout"
    MOMENTUM = "momentum"
    VOLATILITY_HARVESTING = "volatility_harvesting"
    UNKNOWN = "unknown"


class RiskTier(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"
