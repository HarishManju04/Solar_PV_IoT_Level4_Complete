@echo off
setlocal
cd /d "%~dp0"

if not exist .env (
  echo ERROR: backend\.env is missing.
  echo Copy .env.example to .env and enter your TiDB Cloud credentials.
  pause
  exit /b 1
)

if not exist .venv\Scripts\python.exe (
  echo Creating a fresh Python virtual environment...
  py -3.10 -m venv .venv 2>nul
  if errorlevel 1 py -3 -m venv .venv
  if errorlevel 1 (
    echo ERROR: Could not create virtual environment. Install Python 3.10 or newer.
    pause
    exit /b 1
  )
)

.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
if errorlevel 1 goto :error

echo.
echo Checking database connection...
.venv\Scripts\python.exe manage.py check_cloud_db
if errorlevel 1 goto :database_error

echo Applying any pending Django migrations (existing records are not deleted)...
.venv\Scripts\python.exe manage.py migrate --noinput
if errorlevel 1 goto :database_error

echo.
echo Starting Solar PV IoT dashboard...
echo Dashboard: http://127.0.0.1:8000/
echo API health: http://127.0.0.1:8000/api/v1/health/
echo Stop the server with Ctrl+C.
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
goto :eof

:database_error
echo.
echo CLOUD DATABASE CONNECTION FAILED.
echo Check internet access, TiDB IP allowlist, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT and DB_SSL_CA in backend\.env.
echo Do not change DB_ENGINE to SQLite unless you intentionally want local-only storage.
pause
exit /b 1

:error
echo Dependency installation failed. Check Python version and pip output above.
pause
exit /b 1
