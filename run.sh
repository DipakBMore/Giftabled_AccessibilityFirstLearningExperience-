#!/bin/sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m alembic -c backend/alembic.ini upgrade head
python -m uvicorn backend.main:app &
trap "kill $!" EXIT
python -m streamlit run frontend/app.py
