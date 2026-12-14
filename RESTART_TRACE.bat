@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv312\Scripts\python.exe" exit /b 1
".venv312\Scripts\python.exe" trace_control.py restart %*
if errorlevel 1 exit /b 1
