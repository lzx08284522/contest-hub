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
%PY% export.py --restore
%PY% crawler.py
%PY% export.py --merge-catalog
%PY% export.py --merge-manual
%PY% export.py
