@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\python.exe (
  echo ERROR: Start the backend once first so its environment is created.
  pause
  exit /b 1
)
backend\.venv\Scripts\python.exe simulator\run_three_nodes.py --record-csv
pause
