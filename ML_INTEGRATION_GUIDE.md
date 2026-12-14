# Machine Learning integration

- Algorithm: Random Forest Classifier (multi-class).
- Training features: irradiance, temperature, humidity, PV voltage, PV current, PV power, sensor health.
- Target: `fault_label`.
- The model is trained offline in Python and loaded by Django. It is not run on the Pico W.
- Each telemetry POST receives an `ml_prediction` object saved in the telemetry payload and returned by the API. The dashboard displays rule diagnosis and ML prediction separately.
- The existing rule diagnosis remains available as an edge fallback. ML prediction is not allowed to trigger physical cleaning; actuator safety stays with the local rule interlocks.

## Included demo model

The package includes a Random Forest trained on `data/solar_pv_synthetic_demo.csv` so the UI/API can be tested immediately. Each row is marked `SYNTHETIC_DEMO_ONLY`. The UI labels predictions as a synthetic demo. Do not claim this test score is real-world accuracy.

## Better training data

Use real, varied voltage/current/irradiance/temperature observations for each condition with labels verified independently (inspection, controlled test procedure or trusted ground truth). The existing SQLite snapshot has 393 rows but only three unique feature/label combinations, so it is not a useful standalone training set. The local simulator can collect varied scenario readings to verify the pipeline, but its labels are simulator pseudo-labels.

Run `TRAIN_ML_MODEL_WINDOWS.bat` for the included synthetic sample. Run `RUN_LOCAL_NODE_SIMULATOR_WINDOWS.bat` for at least 10 cycles, then `TRAIN_FROM_COLLECTED_DATA_WINDOWS.bat` for simulator pseudo-label training. For real measured data, fill `data/solar_pv_training_template.csv` and run `python ml/train_model.py --csv data/solar_pv_training_template.csv` from the backend directory.

The `class_score_pct` shown by the model is a Random Forest vote score (predict_proba output), not a calibrated probability or guaranteed confidence. Use a held-out collection session/day for final evaluation.
