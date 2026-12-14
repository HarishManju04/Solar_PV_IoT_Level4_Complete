@echo off
setlocal
cd /d "%~dp0"
call backend\TRAIN_FROM_COLLECTED_DATA_WINDOWS.bat
