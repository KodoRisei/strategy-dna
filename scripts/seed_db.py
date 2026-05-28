"""
Seed the database with synthetic strategy fingerprints for similarity search.
Run: make seed (inside Docker) or python scripts/seed_db.py
"""
import asyncio
import sys
import os

sys.path.insert(0, "/app")

import numpy as np
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+asyncpg://sdna:sdna@postgres:5432/strategy_dna"
)

STRATEGY_TEMPLATES = {
    "trend_following": {"sharpe": 1.2, "mdd": -0.15, "smoothness": 0.75, "skew": 0.3},
    "mean_reversion": {"sharpe": 1.5, "mdd": -0.10, "smoothness": 0.82, "skew": -0.5},
    "martingale": {"sharpe": 2.5, "mdd": -0.05, "smoothness": 0.92, "skew": -2.0},
    "grid": {"sharpe": 1.8, "mdd": -0.08, "smoothness": 0.88, "skew": -0.3},
    "scalping": {"sharpe": 1.0, "mdd": -0.12, "smoothness": 0.65, "skew": 0.1},
    "momentum": {"sharpe": 0.9, "mdd": -0.22, "smoothness": 0.70, "skew": 0.5},
    "breakout": {"sharpe": 0.8, "mdd": -0.25, "smoothness": 0.60, "skew": 0.8},
    "volatility_harvesting": {"sharpe": 1.4, "mdd": -0.18, "smoothness": 0.72, "skew": -1.2},
}

RISK_TIERS = {
    "trend_following": "medium",
    "mean_reversion": "low",
    "martingale": "extreme",
    "grid": "high",
    "scalping": "medium",
    "momentum": "high",
    "breakout": "high",
    "volatility_harvesting": "high",
}


async def main():
    engine = create_async_engine(DATABASE_URL)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    from app.infrastructure.database.models import UserModel, AnalysisModel, ReportModel, StrategyFingerprintModel
    from passlib.context import CryptContext
    import uuid

    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    async with SessionLocal() as session:
        # Ensure seed user exists
        from sqlalchemy import select
        seed_user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
        result = await session.execute(select(UserModel).where(UserModel.id == seed_user_id))
        if not result.scalar_one_or_none():
            session.add(UserModel(
                id=seed_user_id,
                email="demo@strategydna.ai",
                hashed_password=pwd_ctx.hash("demo"),
            ))
            await session.commit()

        # Generate 50 synthetic fingerprints
        rng = np.random.default_rng(42)
        count = 0

        for strategy_type, template in STRATEGY_TEMPLATES.items():
            for i in range(6):  # 6 variants per strategy = 48 total
                # Create analysis + report records
                analysis = AnalysisModel(
                    user_id=seed_user_id,
                    status="completed",
                    stage="s9_report",
                    stage_progress=100,
                )
                session.add(analysis)
                await session.flush()

                # Perturb template values
                jitter = rng.normal(0, 0.1, 5)
                classification = {
                    "top_strategy": strategy_type,
                    "probabilities": {
                        s: max(0.01, 0.1 + rng.normal(0, 0.05))
                        for s in STRATEGY_TEMPLATES.keys()
                    },
                    "confidence": min(0.95, 0.7 + abs(jitter[0]) * 0.2),
                }
                # Normalize probabilities
                total = sum(classification["probabilities"].values())
                classification["probabilities"] = {
                    k: v / total for k, v in classification["probabilities"].items()
                }
                classification["probabilities"][strategy_type] = max(
                    0.5, classification["probabilities"].get(strategy_type, 0.5)
                )

                report = ReportModel(
                    analysis_id=analysis.id,
                    strategy_classification=classification,
                    risk_profile={
                        "sharpe_ratio": template["sharpe"] + jitter[1] * 0.2,
                        "max_drawdown": template["mdd"] + jitter[2] * 0.02,
                        "cagr": 0.15 + jitter[3] * 0.05,
                        "risk_tier": RISK_TIERS[strategy_type],
                    },
                    fraud_signals=[],
                    reconstructed_series=[],
                    feature_vector=[0.0] * 256,
                    overall_confidence=0.75 + abs(jitter[4]) * 0.15,
                    ai_explanation=f"Synthetic {strategy_type} strategy fingerprint (seed data).",
                    model_version="seed-0.1.0",
                )
                session.add(report)
                await session.flush()

                # Generate deterministic embedding for this strategy type
                base_vec = rng.normal(0, 1, 1536)
                # Add strategy-specific direction to make same-type vectors cluster
                strategy_direction = rng.normal(0, 0.5, 1536)
                embedding = base_vec + strategy_direction * 3
                embedding = embedding / (np.linalg.norm(embedding) + 1e-8)

                fp = StrategyFingerprintModel(
                    report_id=report.id,
                    strategy_type=strategy_type,
                    risk_tier=RISK_TIERS[strategy_type],
                    is_verified=True,
                    embedding=embedding.tolist(),
                    metadata_json={"seed": True, "variant": i, "template": template},
                )
                session.add(fp)
                count += 1

        await session.commit()
        print(f"Seeded {count} synthetic fingerprints across {len(STRATEGY_TEMPLATES)} strategy types.")

    # Build IVFFlat index now that data exists
    async with engine.begin() as conn:
        await conn.execute(sa.text(
            "CREATE INDEX IF NOT EXISTS ix_fingerprints_embedding_ivfflat "
            "ON strategy_fingerprints USING ivfflat (embedding vector_cosine_ops) "
            "WITH (lists = 10)"  # lists=10 is appropriate for ~50 vectors; use 100+ in production
        ))
    print("IVFFlat index created.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
