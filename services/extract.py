from services.speech import transcribe


def extract(file):
    ext = file.name.rsplit(".", 1)[-1].lower()
    if ext == "txt":
        return file.getvalue().decode("utf-8", errors="replace")
    if ext == "pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(file).pages)
    if ext == "docx":
        from docx import Document
        doc = Document(file)
        rows = [" | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows]
        return "\n".join([p.text for p in doc.paragraphs] + rows)
    if ext == "pptx":
        from pptx import Presentation
        return "\n".join(s.text_frame.text for slide in Presentation(file).slides
                         for s in slide.shapes if s.has_text_frame)
    if ext == "xlsx":
        from openpyxl import load_workbook
        book = load_workbook(file, read_only=True, data_only=True)
        return "\n".join(" | ".join(str(v) for v in row if v is not None)
                         for sheet in book for row in sheet.iter_rows(values_only=True))
    return transcribe(file.getvalue(), "." + ext)
