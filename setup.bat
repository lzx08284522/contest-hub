@echo off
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
echo [Setup] 使用 Python: %PY%
%PY% -m pip install -r requirements.txt
echo [Setup] 檢查 API 設定（不消耗額度）...
%PY% health_check.py
