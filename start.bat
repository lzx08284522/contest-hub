@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if exist ".venv312\Scripts\python.exe" (
  set PY=.venv312\Scripts\python.exe
) else if exist ".venv\Scripts\python.exe" (
  set PY=.venv\Scripts\python.exe
) else if exist ".venv\bin\python.exe" (
  set PY=.venv\bin\python.exe
) else (
  set PY=python
)
set "CONTEST_BIND=127.0.0.1"
if not defined PORT set "PORT=5050"
echo 啟動 Contest Hub 網站：http://127.0.0.1:%PORT%
"%PY%" serve.py
if errorlevel 1 pause
