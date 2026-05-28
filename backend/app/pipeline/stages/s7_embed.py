"""
Stage 7 — Embedding Generation.

Projects feature vector to 1536-d embedding for pgvector similarity search.
Uses PCA embedding model when available; falls back to stable random projection.
"""
import structlog
import numpy as np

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

            feat = np.array(ctx.feature_vector, dtype=float).reshape(1, -1)

            if embed_model is not None and isinstance(embed_model, dict):
                # Apply trained scaler → PCA to get compact semantic embedding
                scaler = embed_model["scaler"]
                pca = embed_model["pca"]
                feat_scaled = scaler.transform(feat)
                pca_vec = pca.transform(feat_scaled)[0]  # shape: (n_components,)
                # Expand to EMBEDDING_DIM via stable random projection
                ctx.embedding = _expand_to_dim(pca_vec, EMBEDDING_DIM)
            else:
                ctx.embedding = _random_projection(ctx.feature_vector, EMBEDDING_DIM)

            logger.info(
                "embed_complete",
                dim=len(ctx.embedding),
                used_model=embed_model is not None,
                analysis_id=str(ctx.analysis_id),
            )
        except Exception as exc:
            ctx.errors["s7_embed"] = str(exc)
            ctx.embedding = [0.0] * EMBEDDING_DIM

        return ctx


def _expand_to_dim(compact: np.ndarray, output_dim: int) -> list[float]:
    """Stable random projection from compact PCA embedding to output_dim."""
    # Use the compact vector's hash as seed for reproducibility
    seed = abs(hash(compact.tobytes())) % (2**31)
    rng = np.random.default_rng(seed)
    P = rng.standard_normal((len(compact), output_dim)) / np.sqrt(output_dim)
    embedding = compact @ P
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm
    return embedding.tolist()


def _random_projection(features: list[float], output_dim: int) -> list[float]:
    """Stable random projection using feature values as seed."""
    import hashlib
    seed_bytes = hashlib.sha256(str(features[:10]).encode()).digest()
    seed = int.from_bytes(seed_bytes[:4], "big")
    rng = np.random.default_rng(seed)

    feat = np.array(features, dtype=float)
    feat_norm = feat / (np.linalg.norm(feat) + 1e-8)
    P = rng.standard_normal((len(feat), output_dim)) / np.sqrt(output_dim)
    embedding = feat_norm @ P
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm
    return embedding.tolist()
