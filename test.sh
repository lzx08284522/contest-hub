#!/usr/bin/env bash
set -e
PY="${PY:-.venv/bin/python}"
[ -x "$PY" ] || PY=python3
"$PY" -m pytest -v
