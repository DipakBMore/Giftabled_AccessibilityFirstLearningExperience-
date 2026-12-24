import uuid
from pathlib import Path

from fastapi import UploadFile

from backend.app.core.config import settings
from backend.app.utils.validators import safe_extension, sanitize_filename


def save_upload(file: UploadFile) -> tuple[str, str, int, str]:
    ext = safe_extension(file.filename)
    name = sanitize_filename(file.filename)
    directory = settings.storage_path
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid.uuid4().hex}_{name}"
    max_bytes = settings.max_upload_mb * 1024 * 1024
    size = 0
    with path.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                path.unlink(missing_ok=True)
                raise ValueError(f"File is too large. Maximum size is {settings.max_upload_mb} MB.")
            out.write(chunk)
    return str(path), name, size, ext


def remove_file(path: str | None) -> None:
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass
