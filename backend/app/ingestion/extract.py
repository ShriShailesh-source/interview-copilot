from pathlib import Path
import io
from docx import Document

SUPPORTED = {'.pdf', '.docx', '.txt', '.md'}

def extract(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError('Unsupported file type. Upload PDF, DOCX, TXT, or MD.')
    if not data:
        return []
    if ext == '.pdf':
        import fitz
        with fitz.open(stream=data, filetype='pdf') as pdf:
            return [(i + 1, p.get_text()) for i, p in enumerate(pdf)]
    if ext == '.docx':
        doc = Document(io.BytesIO(data))
        return [(None, '\n'.join(p.text for p in doc.paragraphs))]
    return [(None, data.decode('utf-8-sig', errors='replace'))]

def chunk_text(text: str, size: int = 1100, overlap: int = 160) -> list[str]:
    text = ' '.join(text.replace('\x00', ' ').split())
    if not text:
        return []
    if size <= overlap:
        raise ValueError('Chunk size must be greater than overlap.')
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            boundary = text.rfind(' ', start + size // 2, end)
            if boundary > start:
                end = boundary
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks
