# Solar PV IoT Level 4 – monitoring, fault diagnosis and ML demo

This project contains three Raspberry Pi Pico W node firmware projects, a Django backend, a Three.js monitoring dashboard, a TiDB Cloud database configuration, a local telemetry simulator, and a Random Forest ML classifier.

## Quick start (Windows)

1. Extract the ZIP.
2. Run `START_BACKEND_WINDOWS.bat`. This uses the original TiDB Cloud settings in `backend/.env`, installs dependencies, verifies the cloud DB, applies migrations and starts Django.
3. Open `http://127.0.0.1:8000/`.
4. Run `RUN_LOCAL_NODE_SIMULATOR_WINDOWS.bat` in another terminal to send authenticated simulated readings through Django into the configured database.
5. Run `TRAIN_ML_MODEL_WINDOWS.bat` to rebuild the synthetic demo model, or see `ML_INTEGRATION_GUIDE.md` for collecting/training your own dataset.

Read `SETUP_AND_RUN_WINDOWS.md` before starting. For direct Wokwi-to-cloud API connection, you must deploy Django to a public HTTPS host and set the `CLOUD_API_URL` in each firmware `config.py`; details are in `CLOUD_DEPLOYMENT_GUIDE.md`.

## Data and safety scope

The original SQLite database snapshot is retained, but the active `.env` uses TiDB Cloud. The included ML demonstration model is trained on synthetic data and must not be reported as field-validated. Soiling and shading are software scenario profiles in the current firmware, not separately measured physical sensors. The cleaning sweep is a simulation and is not a certified PV controller.

**Security:** `backend/.env` contains the TiDB connection details from the uploaded original project. Keep this ZIP private; never commit `.env` or share it publicly.
