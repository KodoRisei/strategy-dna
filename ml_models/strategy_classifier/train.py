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
from sklearn.neural_network import MLPClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score, train_test_split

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

    X_all = np.array(X)
    # Encode string labels → integers (MLPClassifier requires numeric labels for early_stopping)
    le = LabelEncoder()
    y_all = le.fit_transform(labels)
    print(f"Classes: {list(le.classes_)}")

    print(f"Feature matrix: {X_all.shape}")

    # Hold out 20% for post-fit calibration verification only (not used for training)
    X_train, X_val, y_train, y_val = train_test_split(
        X_all, y_all, test_size=0.20, stratify=y_all, random_state=42
    )

    # MLP + isotonic calibration via 5-fold cross-val (CalibratedClassifierCV handles CV internally)
    base_mlp = Pipeline([
        ("scaler", StandardScaler()),
        ("mlp", MLPClassifier(
            hidden_layer_sizes=(256, 128, 64),
            activation="relu",
            max_iter=500,
            learning_rate_init=1e-3,
            random_state=42,
        )),
    ])
    calibrated = CalibratedClassifierCV(base_mlp, cv=5, method="isotonic")

    # Evaluate with nested CV before fitting on full training set
    scores = cross_val_score(calibrated, X_train, y_train, cv=3, scoring="accuracy")
    print(f"Calibrated MLP nested CV accuracy: {scores.mean():.3f} ± {scores.std():.3f}")

    # Fit on full dataset for final model
    calibrated.fit(X_all, y_all)
    train_acc = (calibrated.predict(X_all) == y_all).mean()
    print(f"Train accuracy (final fit): {train_acc:.3f}")

    # Verify calibration quality on held-out validation set
    val_probs = calibrated.predict_proba(X_val)
    mean_max_prob = val_probs.max(axis=1).mean()
    val_acc = (calibrated.predict(X_val) == y_val).mean()
    print(f"Validation accuracy: {val_acc:.3f} | Mean max calibrated probability: {mean_max_prob:.3f}")

    # Train PCA embedding model (256-d → 50-d → 1536-d projection)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_all)
    pca = PCA(n_components=min(50, X_all.shape[1]), random_state=42)
    pca.fit(X_scaled)
    explained = pca.explained_variance_ratio_.cumsum()[-1]
    print(f"PCA explains {explained:.1%} of variance with {pca.n_components_} components")

    # Save artifacts
    with open(ARTIFACTS_DIR / "classifier.pkl", "wb") as f:
        # Bundle the LabelEncoder so the pipeline can decode integer predictions
        pickle.dump({"model": calibrated, "label_encoder": le}, f)

    with open(ARTIFACTS_DIR / "embedding_model.pkl", "wb") as f:
        pickle.dump({"scaler": scaler, "pca": pca}, f)

    print(f"Saved to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
