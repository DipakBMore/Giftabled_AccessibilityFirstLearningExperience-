"""Shared test setup: a throwaway SQLite database and local Chroma storage, set before the app is imported."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_db_dir = Path(tempfile.mkdtemp(prefix="learnable_test_"))
os.environ["DATABASE_URL"] = "sqlite:///" + (_db_dir / "test.db").as_posix()
os.environ["CHROMA_PERSIST_DIR"] = str(_db_dir / "chroma")
os.environ["FILE_STORAGE_DIR"] = str(_db_dir / "uploads")
