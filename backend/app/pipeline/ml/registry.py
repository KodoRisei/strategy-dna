"""Model version registry. Loads trained ML models from disk."""
from __future__ import annotations

import structlog
from pathlib import Path

logger = structlog.get_logger(__name__)

MODELS_DIR = Path(__file__).parent.parent.parent.parent.parent / "ml_models"


class ModelRegistry:
    def __init__(self) -> None:
        self._classifier = None
        self._embedding_model = None
        self._anomaly_detector = None
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return
        self._load_classifier()
        self._load_embedding_model()
        self._loaded = True

    def _load_classifier(self) -> None:
        path = MODELS_DIR / "strategy_classifier" / "artifacts" / "classifier.pkl"
        if path.exists():
            import pickle
            with open(path, "rb") as f:
                self._classifier = pickle.load(f)
            logger.info("classifier_loaded", path=str(path))
        else:
            logger.info("classifier_not_found_using_heuristic", expected_path=str(path))

    def _load_embedding_model(self) -> None:
        path = MODELS_DIR / "strategy_classifier" / "artifacts" / "embedding_model.pkl"
        if path.exists():
            import pickle
            with open(path, "rb") as f:
                self._embedding_model = pickle.load(f)
            logger.info("embedding_model_loaded", path=str(path))

    def get_classifier(self):
        return self._classifier

    def get_embedding_model(self):
        return self._embedding_model


_registry: ModelRegistry | None = None


def get_model_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
        _registry.load()
    return _registry
