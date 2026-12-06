from fastapi.testclient import TestClient
from app.main import app

def test_health_and_upload_duplicate_search_delete():
    with TestClient(app) as client:
        assert client.get('/health').json()['status']=='ok'
        data={'file':('cv.txt',b'Python engineer built a distributed payments platform with Kafka.', 'text/plain')}
        uploaded=client.post('/api/documents/upload',files=data)
        assert uploaded.status_code==200
        did=uploaded.json()['id']
        assert uploaded.json()['chunk_count']>=1
        duplicate=client.post('/api/documents/upload',files=data).json()
        assert duplicate['duplicate'] and duplicate['id']==did
        found=client.get('/api/knowledge/search',params={'q':'distributed payments'}).json()['results']
        assert found and found[0]['document_name']=='cv.txt'
        missing=client.get('/api/knowledge/search',params={'q':'cooking pottery'}).json()['results']
        assert missing==[]
        assert client.delete(f'/api/documents/{did}').json()['deleted']
        assert client.get('/api/knowledge/search',params={'q':'distributed'}).json()['results']==[]

def test_chat_missing_key_and_context(monkeypatch):
    with TestClient(app) as client:
        client.post('/api/documents/upload',files={'file':('notes.md',b'Project Atlas used FastAPI and SQLite.', 'text/markdown')})
        first=client.post('/api/chat',json={'question':'What did Atlas use?'})
        assert first.status_code==200
        body=first.json()
        assert body['conversation_id'] and body['sources'] and not body['ai_configured']
        monkeypatch.setenv('GEMINI_API_KEY','configured-for-test')
        seen={}
        def fake_answer(question,sources,history):
            seen['history']=history
            return 'Grounded follow-up.'
        monkeypatch.setattr('app.main.provider.answer',fake_answer)
        second=client.post('/api/chat',json={'question':'Which database did Atlas use, SQLite?','conversation_id':body['conversation_id']})
        assert second.status_code==200
        assert second.json()['answer']=='Grounded follow-up.'
        assert [m['role'] for m in seen['history']]==['user','assistant']
        history=client.get('/api/conversations/'+body['conversation_id']).json()['messages']
        assert len(history)==4
