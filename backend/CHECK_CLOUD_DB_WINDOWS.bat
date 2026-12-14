@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo ERROR: Run START_BACKEND_WINDOWS.bat first to create the environment.
  pause
  exit /b 1
)
.venv\Scripts\python.exe manage.py check_cloud_db
pause
