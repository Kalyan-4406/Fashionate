from fastapi.testclient import TestClient
from app.main import app

def test_health_and_ui():
    with TestClient(app) as client:
        assert client.get('/api/health').json()['status'] == 'ok'
        assert 'style' in client.get('/').text
