@echo off
setlocal
cd /d "%~dp0"
call backend\CHECK_CLOUD_DB_WINDOWS.bat
