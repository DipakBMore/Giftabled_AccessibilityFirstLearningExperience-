"""Shared test setup: a throwaway SQLite database, set before the app is imported."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_db_dir = tempfile.mkdtemp(prefix="learnable_test_")
os.environ["DATABASE_URL"] = "sqlite:///" + Path(_db_dir, "test.db").as_posix()
