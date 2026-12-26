import re
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from backend.app.utils.validators import clean_text, validate_http_url
from services.extract import extract as extract_uploaded


class _FileLike:
    def __init__(self, path: Path, name: str):
        self.name = name
        self._data = path.read_bytes()
        self._pos = 0

    def getvalue(self) -> bytes:
        return self._data

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            chunk = self._data[self._pos:]
            self._pos = len(self._data)
            return chunk
        chunk = self._data[self._pos:self._pos + size]
        self._pos += len(chunk)
        return chunk

    def seek(self, pos: int, whence: int = 0) -> int:
        if whence == 0:
            self._pos = pos
        elif whence == 1:
            self._pos += pos
        elif whence == 2:
            self._pos = len(self._data) + pos
        else:
            raise ValueError(f"Invalid whence: {whence}")
        return self._pos

    def tell(self) -> int:
        return self._pos


def extract_from_file(file_path: str, file_name: str, file_type: str) -> list[tuple[str, int | None]]:
    """Return (text, page_number) pairs from a stored document."""
    path = Path(file_path)
    if file_type == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(_FileLike(path, file_name))
        return [(page.extract_text() or "", idx + 1) for idx, page in enumerate(reader.pages)]
    return [(extract_uploaded(_FileLike(path, file_name)), None)]


def extract_from_url(url: str) -> list[tuple[str, int | None]]:
    validated = validate_http_url(url)
    with httpx.Client(follow_redirects=True, timeout=20.0, headers={"User-Agent": "LearnAble/1.0"}) as client:
        response = client.get(validated)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
    if "text/html" in content_type or "application/xhtml" in content_type or not content_type:
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "svg"]):
            tag.decompose()
        text = soup.get_text(separator="\n")
        return [(text, None)]
    suffix = ".pdf" if "pdf" in content_type else ".txt" if "text/plain" in content_type else ".bin"
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / ("download" + suffix)
        path.write_bytes(response.content)
        if suffix == ".pdf":
            return extract_from_file(str(path), "download.pdf", "pdf")
        if suffix == ".txt":
            return [(response.content.decode("utf-8", errors="replace"), None)]
    raise ValueError("This link points to a file type that cannot be read")


def clean_and_normalize(text: str) -> str:
    return clean_text(text)


def _units(text: str) -> list[str]:
    units: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if len(stripped) > chunk_unit_limit():
            parts = re.split(r"(?<=[.!?])\s+", stripped)
            units.extend(p.strip() for p in parts if p.strip())
        else:
            units.append(stripped)
    return units


def chunk_unit_limit() -> int:
    return 600


def chunk_pages(
    pages: list[tuple[str, int | None]],
    source_id: str,
    chunk_size: int,
    chunk_overlap: int,
    source_name: str = "",
    source_type: str = "",
) -> list[dict]:
    """Chunk extracted pages with overlap and rich metadata. Sizes are in characters
    (settings default targets ~1000 tokens ~= 4000 chars)."""
    chunks: list[dict] = []
    seen: set[str] = set()
    index = 0
    # normalize sizes defensively
    chunk_size = max(400, int(chunk_size or 1000))
    chunk_overlap = max(0, min(int(chunk_overlap or 0), chunk_size // 2))
    for page_text, page_number in pages:
        cleaned = clean_and_normalize(page_text)
        if not cleaned:
            continue
        buffer = ""
        for unit in _units(cleaned):
            addition = ("\n" if buffer else "") + unit
            if buffer and len(buffer) + len(addition) > chunk_size:
                text = buffer.strip()
                norm = re.sub(r"\s+", " ", text).lower()
                if text and norm not in seen:
                    index += 1
                    seen.add(norm)
                    chunks.append({
                        "text": text,
                        "chunk_identifier": f"{source_id}:chunk:{index}",
                        "page_number": page_number,
                        "chunk_index": index,
                        "source_id": source_id,
                        "source_name": source_name,
                        "source_type": source_type,
                    })
                tail = buffer[-chunk_overlap:] if chunk_overlap > 0 else ""
                buffer = (tail + "\n" + unit).strip()
            else:
                buffer += addition
        if buffer.strip():
            text = buffer.strip()
            norm = re.sub(r"\s+", " ", text).lower()
            if norm not in seen:
                index += 1
                seen.add(norm)
                chunks.append({
                    "text": text,
                    "chunk_identifier": f"{source_id}:chunk:{index}",
                    "page_number": page_number,
                    "chunk_index": index,
                    "source_id": source_id,
                    "source_name": source_name,
                    "source_type": source_type,
                })
    return chunks
