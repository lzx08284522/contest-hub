@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv312\Scripts\python.exe" exit /b 1
echo Trace. http://127.0.0.1:8000/  API http://127.0.0.1:8000/docs
".venv312\Scripts\python.exe" -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
if errorlevel 1 pause
