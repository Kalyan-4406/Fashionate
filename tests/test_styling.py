import io
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)
def test_color():
    b=io.BytesIO(); Image.new('RGB',(100,100),(29,42,78)).save(b,format='PNG')
    r=client.post('/api/analyze',files={'image':('shirt.png',b.getvalue(),'image/png')},data={'category':'top'})
    assert r.status_code==200 and r.json()['garment']['color']=='navy' and r.json()['mode']=='color_estimate'
def test_bad_upload():
    assert client.post('/api/analyze',files={'image':('x.png',b'bad','image/png')}).status_code==400
def test_anchor_and_avoid():
    r=client.post('/api/outfits',json={'anchor':{'category':'top','color':'black'},'profile':{'avoid_colors':['white'],'occasion':'work'}})
    assert r.status_code==200
    assert len(r.json()['plans'])==3
    for plan in r.json()['plans']:
        assert not any(s['category']=='top' or s['color']=='white' for s in plan['slots'])
def test_dress_anchor():
    r=client.post('/api/outfits',json={'anchor':{'category':'dress','color':'pink'}})
    assert all({s['category'] for s in p['slots']}=={'footwear','accessory'} for p in r.json()['plans'])
