#!/usr/bin/env bash
set -e
PY="${PY:-.venv/bin/python}"
[ -x "$PY" ] || PY=python3
echo "啟動 Contest Hub Flask 網站：http://127.0.0.1:5000"
"$PY" app.py
