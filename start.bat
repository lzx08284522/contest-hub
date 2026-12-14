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
echo 啟動 Contest Hub Flask 網站：http://127.0.0.1:5000
"%PY%" app.py
if errorlevel 1 pause
