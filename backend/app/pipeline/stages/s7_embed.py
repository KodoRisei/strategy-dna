"""
Stage 7 — Embedding Generation.

Projects 256-d feature vector to 1536-d embedding for pgvector similarity search.
Phase 1: Uses PCA-like random projection as placeholder.
Phase 6: Trained contrastive embedding model.
"""
import structlog

from app.pipeline.base import PipelineContext

logger = structlog.get_logger(__name__)

EMBEDDING_DIM = 1536


class EmbedStage:
    name = "s7_embed"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.feature_vector:
            ctx.embedding = [0.0] * EMBEDDING_DIM
            return ctx

        try:
            from app.pipeline.ml.registry import get_model_registry
            registry = get_model_registry()
            embed_model = registry.get_embedding_model()

            if embed_model is not None:
                import numpy as np
                feat = np.array(ctx.feature_vector, dtype=float).reshape(1, -1)
                embedding = embed_model.transform(feat)[0]
                ctx.embedding = embedding.tolist()
            else:
                ctx.embedding = _random_projection(ctx.feature_vector, EMBEDDING_DIM)

            logger.info(
                "embed_complete",
                dim=len(ctx.embedding),
                analysis_id=str(ctx.analysis_id),
            )
        except Exception as exc:
            ctx.errors["s7_embed"] = str(exc)
            ctx.embedding = [0.0] * EMBEDDING_DIM

        return ctx


def _random_projection(features: list[float], output_dim: int) -> list[float]:
    """Stable random projection using the feature vector as its own seed."""
    import hashlib
    import numpy as np

    # Deterministic seed from feature values
    seed_bytes = hashlib.sha256(str(features[:10]).encode()).digest()
    seed = int.from_bytes(seed_bytes[:4], "big")
    rng = np.random.default_rng(seed)

    feat = np.array(features, dtype=float)
    feat_norm = feat / (np.linalg.norm(feat) + 1e-8)

    projection_matrix = rng.standard_normal((len(feat), output_dim)) / np.sqrt(output_dim)
    embedding = feat_norm @ projection_matrix

    # L2 normalize
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm

    return embedding.tolist()
