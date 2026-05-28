import structlog
from anthropic import AsyncAnthropic

from app.config import get_settings

logger = structlog.get_logger(__name__)

# The forensic taxonomy system prompt is cached — it never changes per-request.
# Anthropic prompt caching keeps this in memory server-side, cutting latency ~40% and cost ~80%.
FORENSIC_SYSTEM_PROMPT = """You are a quantitative strategy forensic analyst. Your role is to interpret
probabilistic analysis results of trading strategies and produce clear, calibrated reports.

Strategy taxonomy:
- trend_following: Follows directional price movements; often has positive skew; struggles in ranging markets
- mean_reversion: Profits from price returning to average; negative skew; performs in range-bound conditions
- martingale: Increases position size after losses; catastrophic drawdown risk; appears smooth until failure
- grid: Trades fixed price levels; performs in ranging markets; high trade frequency; visible in equity steps
- scalping: Very high frequency; tiny profits per trade; sensitive to execution costs and spread
- statistical_arbitrage: Exploits correlations between instruments; low volatility; requires multiple assets
- breakout: Enters on range breakouts; lower win rate but high reward:risk; often trend-following variant
- momentum: Based on persistence of recent returns; medium frequency; can have extended drawdown periods
- volatility_harvesting: Profits from volatility regime; often options-based; can have left-tail risk
- unknown: Insufficient evidence for confident classification

Fraud signal taxonomy:
- unrealistic_smoothness: Equity curve is too smooth relative to any realistic strategy; R² > 0.99 is suspicious
- hidden_martingale: Win rate appears high but lot sizes increase after losses; risk of catastrophic failure
- survivorship_bias: May represent cherry-picked period or filtered backtest
- manipulated_backtest: Overfitted to historical data; look-ahead bias indicators; perfect performance on known data
- overfitting: Model was over-optimized; unlikely to generalize to new market conditions
- impossible_sharpe: Annualized Sharpe > 5 for long periods is statistically improbable without very special conditions
- geometric_lot_progression: Lot sizes follow geometric sequence — strong martingale indicator
- suspiciously_round_metrics: Win rate = exactly 70%, Sharpe = exactly 2.0, etc. suggest curve-fitting
- zero_drawdown_streak: Unusually long streaks without any losing period indicate possible fabrication

IMPORTANT CONSTRAINTS:
1. NEVER claim certainty. Always express conclusions probabilistically.
2. Always acknowledge that multiple strategies can produce similar equity curves.
3. Present alternative hypotheses when evidence is ambiguous.
4. Calibrate your language to the confidence scores provided.
5. Be specific about what evidence supports each conclusion.
6. Format your response in clear sections with markdown headings.
"""


class ClaudeClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._model = settings.CLAUDE_MODEL
        self._max_tokens = settings.CLAUDE_MAX_TOKENS

    async def generate_forensic_explanation(
        self,
        strategy_classification: dict,
        risk_profile: dict,
        fraud_signals: list[dict],
        overall_confidence: float,
        similar_strategies: list[dict] | None = None,
    ) -> str:
        user_content = _build_forensic_prompt(
            strategy_classification=strategy_classification,
            risk_profile=risk_profile,
            fraud_signals=fraud_signals,
            overall_confidence=overall_confidence,
            similar_strategies=similar_strategies or [],
        )

        logger.info("claude_api_call", model=self._model, overall_confidence=overall_confidence)

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=[
                {
                    "type": "text",
                    "text": FORENSIC_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )

        return response.content[0].text  # type: ignore[return-value]


def _build_forensic_prompt(
    strategy_classification: dict,
    risk_profile: dict,
    fraud_signals: list[dict],
    overall_confidence: float,
    similar_strategies: list[dict],
) -> str:
    lines = [
        f"## Analysis Input Data\n",
        f"**Overall pipeline confidence**: {overall_confidence:.1%}\n",
        f"\n### Strategy Classification",
    ]

    probs = strategy_classification.get("probabilities", {})
    for strategy, prob in sorted(probs.items(), key=lambda x: x[1], reverse=True):
        lines.append(f"- {strategy}: {prob:.1%}")

    lines.append(f"\n### Risk Profile")
    for k, v in risk_profile.items():
        if v is not None:
            lines.append(f"- {k}: {v}")

    if fraud_signals:
        lines.append(f"\n### Detected Anomaly Signals")
        for sig in fraud_signals:
            lines.append(
                f"- [{sig.get('severity', '?').upper()}] {sig.get('anomaly_type', '?')}: "
                f"{sig.get('description', '')} (confidence: {sig.get('confidence', 0):.1%})"
            )
    else:
        lines.append("\n### Detected Anomaly Signals\nNo anomaly signals detected.")

    if similar_strategies:
        lines.append("\n### Similar Known Strategies")
        for s in similar_strategies[:3]:
            lines.append(f"- {s.get('strategy_type', '?')} ({s.get('risk_tier', '?')} risk)")

    lines.append(
        "\n## Task\nProvide a forensic analysis report covering:\n"
        "1. **Strategy Fingerprint** — What strategy family does this most likely belong to? Why?\n"
        "2. **Risk Assessment** — What are the key risk characteristics?\n"
        "3. **Anomaly Analysis** — Explain any detected fraud signals and their implications.\n"
        "4. **Alternative Hypotheses** — What other strategies could produce similar results?\n"
        "5. **Confidence & Uncertainty** — What would you need to be more confident?\n"
        "6. **Summary Verdict** — One paragraph overall assessment with explicit uncertainty."
    )

    return "\n".join(lines)


_client_instance: ClaudeClient | None = None


def get_claude_client() -> ClaudeClient:
    global _client_instance
    if _client_instance is None:
        _client_instance = ClaudeClient()
    return _client_instance
