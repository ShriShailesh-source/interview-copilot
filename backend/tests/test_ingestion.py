import io
import pytest
from docx import Document
from app.ingestion.extract import extract, chunk_text

def test_text_extraction_and_chunk_overlap():
    text=' '.join(f'word{i}' for i in range(500))
    chunks=chunk_text(text, size=220, overlap=40)
    assert len(chunks)>2
    assert chunks[0].split()[-1] in chunks[1]
    assert extract('notes.txt', b'hello')[0][1]=='hello'

def test_empty_and_unsupported_documents():
    assert chunk_text('  \0 \n')==[]
    assert extract('empty.md',b'')==[]
    with pytest.raises(ValueError): extract('payload.exe',b'no')

def test_pdf_extraction():
    fitz=pytest.importorskip('fitz', reason='PyMuPDF native extension is blocked by the host application control policy')
    pdf=fitz.open(); page=pdf.new_page(); page.insert_text((72,72),'Career history')
    data=pdf.tobytes(); pdf.close()
    result=extract('cv.pdf',data)
    assert result[0][0]==1 and 'Career history' in result[0][1]

def test_docx_extraction():
    doc=Document(); doc.add_paragraph('Built reliable systems.')
    stream=io.BytesIO(); doc.save(stream)
    assert 'reliable systems' in extract('work.docx',stream.getvalue())[0][1]
