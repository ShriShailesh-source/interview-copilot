import hashlib, json, os, uuid
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app.database.db import connect, init_db
from app.ingestion.extract import SUPPORTED, extract, chunk_text
from app.retrieval.service import search
from app.intelligence.provider import GeminiProvider

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
app = FastAPI(title='Interview Copilot API', version='0.1.0', description='Local-first personal knowledge API')
app.add_middleware(CORSMiddleware, allow_origins=['http://127.0.0.1:5173','http://localhost:5173','file://'], allow_credentials=False, allow_methods=['*'], allow_headers=['*'])
provider = GeminiProvider()
MAX_FILE_SIZE = 20 * 1024 * 1024

@app.on_event('startup')
def startup(): init_db()

@app.get('/health')
def health():
    init_db()
    return {'status':'ok','ai_configured':provider.configured}

@app.get('/api/projects')
def list_projects():
    with connect() as db: return [dict(r) for r in db.execute('SELECT p.*,count(d.id) document_count FROM projects p LEFT JOIN documents d ON d.project_id=p.id GROUP BY p.id ORDER BY p.name').fetchall()]

class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default='', max_length=1000)

@app.post('/api/projects')
def create_project(body: ProjectIn):
    pid = str(uuid.uuid4())
    try:
        with connect() as db: db.execute('INSERT INTO projects(id,name,description) VALUES(?,?,?)',(pid,body.name.strip(),body.description))
    except Exception as e: raise HTTPException(409, 'Project name already exists or is invalid.') from e
    return {'id':pid,'name':body.name.strip(),'description':body.description}

@app.post('/api/documents/upload')
async def upload(file: UploadFile = File(...), project_id: str | None = Form(default=None)):
    name = Path(file.filename or '').name
    if Path(name).suffix.lower() not in SUPPORTED: raise HTTPException(415, 'Supported formats: PDF, DOCX, TXT, MD.')
    data = await file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE: raise HTTPException(413, 'File exceeds the 20 MB limit.')
    digest = hashlib.sha256(data).hexdigest()
    with connect() as db:
        existing = db.execute('SELECT id,name,status FROM documents WHERE sha256=?',(digest,)).fetchone()
        if existing: return {**dict(existing), 'duplicate':True, 'chunk_count':db.execute('SELECT count(*) FROM chunks WHERE document_id=?',(existing['id'],)).fetchone()[0]}
        if project_id and not db.execute('SELECT 1 FROM projects WHERE id=?',(project_id,)).fetchone(): raise HTTPException(404,'Project not found.')
        try: pages = extract(name,data)
        except Exception as e: raise HTTPException(422, f'Could not read document: {type(e).__name__}.') from e
        chunks=[]
        for page,text in pages:
            chunks.extend((page,s) for s in chunk_text(text))
        if not chunks: raise HTTPException(422,'No readable text was found in this document.')
        did=str(uuid.uuid4())
        db.execute('INSERT INTO documents(id,name,sha256,file_type,size,project_id,status) VALUES(?,?,?,?,?,?,?)',(did,name,digest,Path(name).suffix.lower()[1:],len(data),project_id,'ready'))
        for i,(page,content) in enumerate(chunks):
            cid=str(uuid.uuid4())
            db.execute('INSERT INTO chunks(id,document_id,content,page,ordinal) VALUES(?,?,?,?,?)',(cid,did,content,page,i))
            db.execute('INSERT INTO chunks_fts(content,document_id,chunk_id) VALUES(?,?,?)',(content,did,cid))
    return {'id':did,'name':name,'status':'ready','chunk_count':len(chunks),'duplicate':False}

@app.get('/api/documents')
def documents():
    with connect() as db: return [dict(r) for r in db.execute('SELECT d.id,d.name,d.file_type,d.size,d.project_id,d.status,d.error,d.created_at,p.name project_name,(SELECT count(*) FROM chunks c WHERE c.document_id=d.id) chunk_count FROM documents d LEFT JOIN projects p ON p.id=d.project_id ORDER BY d.created_at DESC').fetchall()]

@app.get('/api/documents/{document_id}')
def document_detail(document_id: str):
    with connect() as db:
        row=db.execute('SELECT * FROM documents WHERE id=?',(document_id,)).fetchone()
        if not row: raise HTTPException(404,'Document not found.')
        return {**dict(row),'chunks':[dict(c) for c in db.execute('SELECT id,page,ordinal,content FROM chunks WHERE document_id=? ORDER BY ordinal',(document_id,))]}

@app.delete('/api/documents/{document_id}')
def delete_document(document_id: str):
    with connect() as db:
        rows=db.execute('SELECT id FROM chunks WHERE document_id=?',(document_id,)).fetchall()
        if not db.execute('SELECT 1 FROM documents WHERE id=?',(document_id,)).fetchone(): raise HTTPException(404,'Document not found.')
        db.executemany('DELETE FROM chunks_fts WHERE chunk_id=?',[(r['id'],) for r in rows])
        db.execute('DELETE FROM documents WHERE id=?',(document_id,))
    return {'deleted':True}

@app.get('/api/knowledge/search')
def knowledge_search(q: str, limit: int = 6, project_id: str | None = None):
    init_db()
    try: results=search(q,limit,project_id)
    except Exception as e: raise HTTPException(400,'Search query could not be processed.') from e
    return {'query':q,'results':results}

class ChatIn(BaseModel):
    question: str = Field(min_length=1,max_length=4000)
    conversation_id: str | None = None
    project_id: str | None = None

@app.post('/api/chat')
def chat(body: ChatIn):
    question=body.question.strip()
    if not question: raise HTTPException(422,'Question cannot be blank.')
    with connect() as db:
        cid=body.conversation_id or str(uuid.uuid4())
        if body.conversation_id and not db.execute('SELECT 1 FROM conversations WHERE id=?',(cid,)).fetchone(): raise HTTPException(404,'Conversation not found.')
        if not body.conversation_id: db.execute('INSERT INTO conversations(id,title) VALUES(?,?)',(cid,question[:80]))
        history=[dict(r) for r in db.execute('SELECT role,content FROM messages WHERE conversation_id=? ORDER BY rowid DESC LIMIT 12',(cid,)).fetchall()][::-1]
    sources=search(question,6,body.project_id)
    if not sources:
        answer='I could not find supporting information in your indexed documents. Try a different query or add relevant documents.'
    elif not provider.configured:
        answer='I found relevant passages below. Configure GEMINI_API_KEY in the backend .env file to generate a grounded answer.'
    else:
        try: answer=provider.answer(question,sources,history)
        except Exception: raise HTTPException(502,'The AI provider could not generate a response. Check the Gemini key and connection.')
    with connect() as db:
        db.execute('INSERT INTO messages(id,conversation_id,role,content,sources) VALUES(?,?,?,?,?)',(str(uuid.uuid4()),cid,'user',question,'[]'))
        db.execute('INSERT INTO messages(id,conversation_id,role,content,sources) VALUES(?,?,?,?,?)',(str(uuid.uuid4()),cid,'assistant',answer,json.dumps([{'document_id':s['document_id'],'document_name':s['document_name'],'page':s['page'],'chunk_id':s['chunk_id']} for s in sources])))
    return {'conversation_id':cid,'answer':answer,'sources':sources,'ai_configured':provider.configured,'insufficient_evidence':not bool(sources)}

@app.get('/api/conversations/{conversation_id}')
def conversation(conversation_id: str):
    with connect() as db:
        row=db.execute('SELECT * FROM conversations WHERE id=?',(conversation_id,)).fetchone()
        if not row: raise HTTPException(404,'Conversation not found.')
        return {'conversation':dict(row),'messages':[dict(r) for r in db.execute('SELECT * FROM messages WHERE conversation_id=? ORDER BY rowid',(conversation_id,)).fetchall()]}

@app.delete('/api/conversations/{conversation_id}')
def clear_conversation(conversation_id: str):
    with connect() as db: db.execute('DELETE FROM conversations WHERE id=?',(conversation_id,))
    return {'deleted':True}
