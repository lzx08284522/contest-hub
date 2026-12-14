@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist ".venv312\Scripts\python.exe" (
  py -3.12 -m venv .venv312 || exit /b 1
)
set "PY=.venv312\Scripts\python.exe"
echo [Setup] 使用 Python: %PY%
"%PY%" -m pip install -r requirements.txt || exit /b 1
"%PY%" -m playwright install chromium || exit /b 1
echo [Setup] 檢查 API 設定（不消耗額度）...
%PY% health_check.py
