@echo off
setlocal
cd /d "%~dp0"
call backend\TRAIN_ML_MODEL_WINDOWS.bat
