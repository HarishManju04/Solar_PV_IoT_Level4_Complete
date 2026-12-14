@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo ERROR: Run START_BACKEND_WINDOWS.bat first.
  pause
  exit /b 1
)
if not exist data\collected_simulator_training_data.csv (
  echo ERROR: No simulator CSV found.
  echo Run RUN_LOCAL_NODE_SIMULATOR_WINDOWS.bat and keep it running for at least 10 cycles.
  pause
  exit /b 1
)
.venv\Scripts\python.exe ml\train_model.py --csv data\collected_simulator_training_data.csv
if errorlevel 1 (
  echo Training failed. Keep collecting varied samples; each class needs at least 5 unique rows and total at least 30.
  pause
  exit /b 1
)
echo Trained with simulator pseudo-labels. This is not independent field validation.
pause
