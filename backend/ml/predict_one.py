"""Run one example prediction from the saved Random Forest model."""
from pathlib import Path
import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent / "solar_pv_fault_model.joblib"
if not MODEL_PATH.is_file():
    raise SystemExit("Model not found. Run TRAIN_ML_MODEL_WINDOWS.bat first.")
bundle = joblib.load(MODEL_PATH)
reading = {
    "irradiance_w_m2": 850,
    "temperature_c": 35,
    "humidity_pct": 45,
    "pv_voltage_v": 30,
    "pv_current_a": 3.7,
    "pv_power_w": 111,
    "sensor_health_pct": 98,
}
features = bundle["features"]
frame = pd.DataFrame([[reading.get(name) for name in features]], columns=features)
print("Predicted condition:", bundle["model"].predict(frame)[0])
print("Model source:", bundle.get("metadata", {}).get("model_source", "unknown"))
print("Class vote scores (not calibrated probabilities):")
probs = bundle["model"].predict_proba(frame)[0]
for name, value in sorted(zip(bundle["model"].classes_, probs), key=lambda p: p[1], reverse=True):
    print(f"  {name}: {value:.1%}")
