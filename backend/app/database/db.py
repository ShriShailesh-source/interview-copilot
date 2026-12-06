import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

def db_path() -> Path:
    base = Path(os.getenv('INTERVIEW_COPILOT_DATA', Path.home() / 'AppData' / 'Roaming' / 'InterviewCopilot'))
    base.mkdir(parents=True, exist_ok=True)
    return base / 'copilot.sqlite3'

@contextmanager
def connect():
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, description TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE, file_type TEXT NOT NULL, size INTEGER NOT NULL, project_id TEXT REFERENCES projects(id) ON DELETE SET NULL, status TEXT NOT NULL DEFAULT 'ready', error TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, content TEXT NOT NULL, page INTEGER, ordinal INTEGER NOT NULL);
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(content, document_id UNINDEXED, chunk_id UNINDEXED, tokenize='unicode61');
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT 'New conversation', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL, sources TEXT NOT NULL DEFAULT '[]', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS chunks_document_idx ON chunks(document_id);
        CREATE INDEX IF NOT EXISTS messages_conversation_idx ON messages(conversation_id, created_at);
        ''')
