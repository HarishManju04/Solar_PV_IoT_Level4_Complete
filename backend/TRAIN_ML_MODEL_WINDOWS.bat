@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo ERROR: Run START_BACKEND_WINDOWS.bat first.
  pause
  exit /b 1
)
echo Training the included SYNTHETIC demonstration dataset.
echo This verifies the ML pipeline only; it is not real measured PV data.
.venv\Scripts\python.exe ml\train_model.py --csv data\solar_pv_synthetic_demo.csv
if errorlevel 1 (
  echo Training failed. Review the dataset and error above.
  pause
  exit /b 1
)
echo.
echo Demo model created. Restart Django if it is running.
pause
