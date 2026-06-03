"""
Evaluate the trained strategy classifier on a fresh synthetic test set.

Usage: python ml_models/strategy_classifier/evaluate.py

Reports:
  - Overall accuracy
  - Per-class precision / recall / F1
  - Calibration: mean confidence vs actual accuracy (reliability)
  - Expected Calibration Error (ECE)
"""
import sys
import pickle
from pathlib import Path

_repo_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(_repo_root / "backend"))
sys.path.insert(0, str(_repo_root))

import numpy as np
from sklearn.metrics import classification_report

from ml_models.datasets.synthetic_generator import generate_dataset
from app.pipeline.ml.feature_extractors.curve_features import extract_curve_features
from app.pipeline.ml.feature_extractors.behavioral_features import extract_behavioral_features
from app.pipeline.stages.s4_feature_eng import _to_fixed_vector

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"


def extract_features(equity: np.ndarray) -> list[float]:
    curve = extract_curve_features(equity)
    behavioral = extract_behavioral_features(equity)
    return _to_fixed_vector({**curve, **behavioral})


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    """ECE: weighted mean |confidence - accuracy| across probability bins."""
    max_probs = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    correct = (predictions == labels).astype(float)

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (max_probs >= lo) & (max_probs < hi)
        if mask.sum() == 0:
            continue
        bin_conf = max_probs[mask].mean()
        bin_acc = correct[mask].mean()
        ece += mask.mean() * abs(bin_conf - bin_acc)
    return float(ece)


def main():
    clf_path = ARTIFACTS_DIR / "classifier.pkl"
    if not clf_path.exists():
        print(f"ERROR: {clf_path} not found. Run train.py first.")
        sys.exit(1)

    with open(clf_path, "rb") as f:
        artifact = pickle.load(f)

    if isinstance(artifact, dict) and "model" in artifact:
        model = artifact["model"]
        le = artifact.get("label_encoder")
    else:
        model = artifact
        le = None

    print("Generating fresh test set (100 samples/class)…")
    curves, str_labels = generate_dataset(samples_per_class=100)

    print(f"Extracting features from {len(curves)} curves…")
    X = np.array([extract_features(c) for c in curves])

    if le is not None:
        y = le.transform(str_labels)
        class_names = list(le.classes_)
    else:
        unique = sorted(set(str_labels))
        label_map = {s: i for i, s in enumerate(unique)}
        y = np.array([label_map[s] for s in str_labels])
        class_names = unique

    probs = model.predict_proba(X)
    preds = model.predict(X)

    if le is not None:
        pred_labels = le.inverse_transform(preds)
        true_labels = le.inverse_transform(y)
    else:
        pred_labels = np.array([class_names[p] for p in preds])
        true_labels = np.array([class_names[p] for p in y])

    accuracy = (pred_labels == true_labels).mean()
    ece = expected_calibration_error(probs, y)
    mean_max_conf = probs.max(axis=1).mean()

    print("\n" + "=" * 60)
    print(f"  Overall accuracy : {accuracy:.3f}  ({accuracy*100:.1f}%)")
    print(f"  ECE (calibration): {ece:.4f}  (lower is better, 0 = perfect)")
    print(f"  Mean max confidence: {mean_max_conf:.3f}")
    print("=" * 60)
    print("\nPer-class report:")
    print(classification_report(true_labels, pred_labels, target_names=class_names))

    # Reliability diagram (text)
    print("Reliability (confidence bin → accuracy):")
    max_probs = probs.max(axis=1)
    correct = (pred_labels == true_labels).astype(float)
    bins = np.linspace(0.0, 1.0, 11)
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (max_probs >= lo) & (max_probs < hi)
        if mask.sum() == 0:
            continue
        bin_acc = correct[mask].mean()
        bar = "█" * int(bin_acc * 20)
        print(f"  [{lo:.1f}-{hi:.1f}] n={mask.sum():4d}  acc={bin_acc:.2f}  {bar}")


if __name__ == "__main__":
    main()
