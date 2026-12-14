"""Train a Random Forest model for the Solar PV fault classifier.

The CSV must contain seven numerical sensor features plus fault_label. Optional
`data_source` is saved into model metadata so synthetic or pseudo-labelled data
is never mistaken for independently verified field measurements.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

FEATURES = [
    "irradiance_w_m2", "temperature_c", "humidity_pct", "pv_voltage_v",
    "pv_current_a", "pv_power_w", "sensor_health_pct",
]
TARGET = "fault_label"


def main():
    parser = argparse.ArgumentParser(description="Train the Solar PV Random Forest fault classifier")
    parser.add_argument("--csv", required=True, help="CSV dataset containing sensor features and fault_label")
    parser.add_argument("--test-size", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent / "solar_pv_fault_model.joblib"))
    args = parser.parse_args()
    if not 0.10 <= args.test_size <= 0.40:
        raise SystemExit("--test-size must be between 0.10 and 0.40")

    csv_path = Path(args.csv).expanduser().resolve()
    if not csv_path.is_file():
        raise SystemExit(f"Dataset not found: {csv_path}")
    df = pd.read_csv(csv_path)
    missing = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if missing:
        raise SystemExit("Missing required CSV columns: " + ", ".join(missing))

    for col in FEATURES:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df[TARGET] = df[TARGET].astype("string").str.strip().str.upper()
    df = df.dropna(subset=[TARGET])
    df = df[df[TARGET] != ""]
    before = len(df)
    df = df.drop_duplicates(subset=FEATURES + [TARGET]).reset_index(drop=True)
    duplicates_removed = before - len(df)
    counts = df[TARGET].value_counts().sort_index()
    if len(counts) < 2:
        raise SystemExit("At least two fault_label classes are required.")
    if int(counts.min()) < 5:
        raise SystemExit("Each class needs at least 5 distinct samples. Current counts:\n" + counts.to_string())
    if len(df) < 30:
        raise SystemExit(f"Only {len(df)} distinct rows remain; collect at least 30 before training.")

    # Preserve dataset provenance; this is shown in the API/dashboard.
    if "data_source" in df.columns:
        sources = sorted({str(x).strip() for x in df["data_source"].dropna().unique() if str(x).strip()})
    else:
        sources = ["USER_SUPPLIED_DATASET_ORIGIN_NOT_DECLARED"]
    if sources == ["SYNTHETIC_DEMO_ONLY"]:
        model_source = "synthetic_demo"
    elif any("PSEUDO" in x.upper() or "SIMULATOR" in x.upper() for x in sources):
        model_source = "simulator_or_pseudo_labelled"
    else:
        model_source = "user_supplied_dataset"

    X, y = df[FEATURES], df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=args.seed, stratify=y
    )
    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=300, max_features="sqrt", class_weight="balanced_subsample",
            min_samples_leaf=2, random_state=args.seed, n_jobs=-1,
        )),
    ])
    pipeline.fit(X_train, y_train)
    predicted = pipeline.predict(X_test)
    labels = sorted(y.unique().tolist())
    report_text = classification_report(y_test, predicted, zero_division=0)
    report_dict = classification_report(y_test, predicted, zero_division=0, output_dict=True)
    matrix = confusion_matrix(y_test, predicted, labels=labels)
    accuracy = float(accuracy_score(y_test, predicted))
    balanced = float(balanced_accuracy_score(y_test, predicted))
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "model_name": "RandomForestClassifier",
        "model_source": model_source,
        "data_sources": sources,
        "training_rows": int(len(df)),
        "duplicate_rows_removed": int(duplicates_removed),
        "features": FEATURES,
        "classes": labels,
        "class_counts": {str(k): int(v) for k, v in counts.items()},
        "test_accuracy": accuracy,
        "test_balanced_accuracy": balanced,
        "warning": "Synthetic/demo or pseudo-labelled metrics are not real-world validation." if model_source != "user_supplied_dataset" else "Validate with a separate collection session before reporting performance.",
    }
    joblib.dump({"model": pipeline, "features": FEATURES, "classes": labels, "metadata": metadata}, out_path)
    metrics_path = out_path.with_name("solar_pv_model_metrics.json")
    metrics = dict(metadata)
    metrics.update({
        "dataset_file": csv_path.name,
        "classification_report": report_dict,
        "confusion_matrix_labels": labels,
        "confusion_matrix": matrix.tolist(),
    })
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"Distinct rows: {len(df)} (removed exact duplicates: {duplicates_removed})")
    print("Class distribution:\n" + counts.to_string())
    print(f"Test accuracy: {accuracy:.3f}")
    print(f"Balanced accuracy: {balanced:.3f}")
    print("\nClassification report:\n" + report_text)
    print("Confusion matrix labels:", labels)
    print(matrix)
    print("\nModel saved:", out_path)
    print("Metrics saved:", metrics_path)
    print("Model source:", model_source)
    if model_source != "user_supplied_dataset":
        print("WARNING: This model is for pipeline demonstration only, not real-world performance claims.")

if __name__ == "__main__":
    main()
