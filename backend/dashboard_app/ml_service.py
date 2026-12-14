"""Load the trained Solar PV classifier and predict from API telemetry."""
from functools import lru_cache
from pathlib import Path
import math
import joblib
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BACKEND_DIR / "ml" / "solar_pv_fault_model.joblib"

@lru_cache(maxsize=1)
def _load_bundle(path: str, modified_ns: int):
    return joblib.load(path)

def get_model_status():
    if not MODEL_PATH.is_file():
        return {"status": "model_not_trained", "model_file": MODEL_PATH.name}
    try:
        bundle = _load_bundle(str(MODEL_PATH), MODEL_PATH.stat().st_mtime_ns)
        metadata = bundle.get("metadata", {})
        return {
            "status": "ready",
            "model_name": metadata.get("model_name", "RandomForestClassifier"),
            "model_source": metadata.get("model_source", "unknown"),
            "classes": bundle.get("classes", []),
            "trained_rows": metadata.get("training_rows"),
            "test_accuracy": metadata.get("test_accuracy"),
            "warning": metadata.get("warning", ""),
        }
    except Exception as exc:
        return {"status": "model_load_error", "error_type": type(exc).__name__}

def predict_from_telemetry(payload: dict) -> dict:
    if not MODEL_PATH.is_file():
        return {"status": "model_not_trained", "message": "Train a model before enabling ML predictions."}
    try:
        bundle = _load_bundle(str(MODEL_PATH), MODEL_PATH.stat().st_mtime_ns)
        features = bundle["features"]
        values, valid_count = [], 0
        for name in features:
            raw = payload.get(name)
            try:
                value = float(raw)
                if not math.isfinite(value):
                    value = float("nan")
                else:
                    valid_count += 1
            except (TypeError, ValueError):
                value = float("nan")
            values.append(value)
        if valid_count < 4:
            return {"status": "insufficient_data", "message": "At least four numeric sensor features are needed."}
        frame = pd.DataFrame([values], columns=features)
        model = bundle["model"]
        label = str(model.predict(frame)[0])
        scores = {}
        score = None
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(frame)[0]
            scores = {str(c): round(float(p) * 100, 2) for c, p in zip(model.classes_, probabilities)}
            score = max(scores.values()) if scores else None
        metadata = bundle.get("metadata", {})
        return {
            "status": "ok",
            "fault_label": label,
            "class_score_pct": score,
            "class_scores_pct": scores,
            "model_source": metadata.get("model_source", "unknown"),
        }
    except Exception as exc:
        return {"status": "prediction_error", "error_type": type(exc).__name__}
