import io
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from app import styling, vision
client=TestClient(app)
def test_ai_failure_falls_back(monkeypatch):
    async def fail(*args):raise RuntimeError('not configured')
    monkeypatch.setattr(vision,'llm_json',fail)
    b=io.BytesIO();Image.new('RGB',(80,80),'black').save(b,format='PNG')
    r=client.post('/api/analyze',files={'image':('x.png',b.getvalue(),'image/png')},data={'use_ai':'true'}).json()
    assert r['mode']=='color_estimate' and 'unavailable' in r['notice']
def test_invalid_ai_plan_fallback(monkeypatch):
    async def bad(*args):return {'plans':[{'title':'a','rationale':'b','slots':[{'category':'top','color':'white','description':'shirt'}]}]*3}
    monkeypatch.setattr(styling,'llm_json',bad)
    assert client.post('/api/outfits',json={'use_ai':True,'anchor':{'category':'top','color':'black'}}).json()['mode']=='rules'
def test_unconfigured_shopping(monkeypatch):
    monkeypatch.delenv('SERPAPI_KEY',raising=False)
    assert client.get('/api/live-search?q=shirt').json()['mode']=='unavailable'
def test_invalid_budget():
    assert client.post('/api/outfits',json={'profile':{'budget':-1}}).status_code==422
