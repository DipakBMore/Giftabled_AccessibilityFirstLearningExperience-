import re
from urllib.parse import urlparse

ALLOWED_DOCUMENT_EXTENSIONS = {
    "txt", "pdf", "docx", "pptx", "xlsx", "mp3", "wav", "m4a", "mp4",
}


def safe_extension(filename: str) -> str:
    name = (filename or "").strip()
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if not ext or ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError("Unsupported file type. Allowed: " + ", ".join(sorted(ALLOWED_DOCUMENT_EXTENSIONS)))
    return ext


def sanitize_filename(filename: str) -> str:
    base = (filename or "upload").replace("\\", "/").rsplit("/", 1)[-1]
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return base[:180] or "upload"


def clean_text(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def validate_http_url(url: str) -> str:
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Enter a valid http:// or https:// URL")
    return url.strip()
