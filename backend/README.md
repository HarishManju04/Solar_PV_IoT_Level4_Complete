# Solar PV IoT Django backend

The checked-in local `.env` (private to this downloaded project) retains the original TiDB Cloud connection. Run `run_windows.bat` from this folder, or use the root-level `START_BACKEND_WINDOWS.bat`. The setup installs `django-tidb`, `mysqlclient`, pandas, scikit-learn and joblib, verifies the live TiDB connection, applies pending migrations, and starts the dashboard.

For an offline/local-only test, change `DB_ENGINE` to `django.db.backends.sqlite3` in `.env`. This uses `db.sqlite3` and is not cloud storage.

ML prediction is served by `dashboard_app/ml_service.py`. Train with `ml/train_model.py`. See the root `SETUP_AND_RUN_WINDOWS.md` and `CLOUD_DEPLOYMENT_GUIDE.md`.
