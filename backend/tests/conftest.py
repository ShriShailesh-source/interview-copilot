import os
import pytest

@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv('INTERVIEW_COPILOT_DATA', str(tmp_path))
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    from app.database.db import init_db
    init_db()
