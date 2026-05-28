"""
Train the strategy classifier on synthetic equity curves.

Usage: python ml_models/strategy_classifier/train.py

Outputs:
  ml_models/strategy_classifier/artifacts/classifier.pkl
  ml_models/strategy_classifier/artifacts/embedding_model.pkl
"""
import sys
import pickle
from pathlib import Path

_repo_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(_repo_root / "backend"))
sys.path.insert(0, str(_repo_root))

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score

from ml_models.datasets.synthetic_generator import generate_dataset
from app.pipeline.ml.feature_extractors.curve_features import extract_curve_features
from app.pipeline.ml.feature_extractors.behavioral_features import extract_behavioral_features
from app.pipeline.stages.s4_feature_eng import _to_fixed_vector

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(exist_ok=True)


def extract_features(equity: np.ndarray) -> list[float]:
    """Extract 256-d feature vector — same representation as the pipeline."""
    curve = extract_curve_features(equity)
    behavioral = extract_behavioral_features(equity)
    merged = {**curve, **behavioral}
    return _to_fixed_vector(merged)


def main():
    print("Generating synthetic training data…")
    curves, labels = generate_dataset(samples_per_class=200)

    print(f"Extracting features from {len(curves)} curves…")
    X = []
    for i, curve in enumerate(curves):
        if i % 100 == 0:
            print(f"  {i}/{len(curves)}")
        X.append(extract_features(curve))

    X_padded = np.array(X)
    y = np.array(labels)

    print(f"Feature matrix: {X_padded.shape}")

    # Train logistic regression classifier
    classifier = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=42)),
    ])

    scores = cross_val_score(classifier, X_padded, y, cv=5, scoring="accuracy")
    print(f"Cross-val accuracy: {scores.mean():.3f} ± {scores.std():.3f}")

    classifier.fit(X_padded, y)

    # Train PCA embedding model (256-d → 50-d, then pad to 1536-d)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_padded)
    pca = PCA(n_components=min(50, X_padded.shape[1]), random_state=42)
    pca.fit(X_scaled)

    # Save
    with open(ARTIFACTS_DIR / "classifier.pkl", "wb") as f:
        pickle.dump(classifier, f)

    with open(ARTIFACTS_DIR / "embedding_model.pkl", "wb") as f:
        pickle.dump({"scaler": scaler, "pca": pca}, f)

    print(f"Saved classifier and embedding model to {ARTIFACTS_DIR}")
    print(f"Classes: {classifier.classes_}")


if __name__ == "__main__":
    main()
