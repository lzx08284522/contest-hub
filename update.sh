#!/usr/bin/env bash
set -e
PY="${PY:-.venv/bin/python}"
[ -x "$PY" ] || PY=python3
"$PY" export.py --restore
"$PY" crawler.py
"$PY" export.py --merge-catalog
"$PY" export.py --merge-manual
"$PY" export.py
