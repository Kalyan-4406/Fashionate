from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_demo_prices():
    response=client.get('/api/products',params={'category':'top','color':'black'}).json()
    assert len(response['products'])==3
    p=response['products'][0]; assert p['source']=='demo'
    result=client.get('/api/products/'+p['id']+'/offers').json()
    assert result['match']=='demo' and result['offers'][0]['price']<=result['offers'][1]['price']
def test_budget():
    r=client.post('/api/outfits',json={'profile':{'budget':3000}}).json()
    assert all(p['shopping']['total']<=3000 for p in r['plans'])
    r=client.post('/api/outfits',json={'profile':{'budget':200}}).json()
    assert all(p['shopping']['status']=='over_budget' for p in r['plans'])
def test_owned():
    r=client.post('/api/outfits',json={'anchor':{'category':'top','color':'black'},'wardrobe':[{'category':'bottom','color':'beige','description':'My trousers'}]}).json()
    assert any(i['owned'] and i['cost']==0 for i in r['plans'][0]['shopping']['items'])
def test_size_filter():
    r=client.post('/api/outfits',json={'profile':{'shoe_size':'unavailable'}}).json()
    assert all('footwear' in p['shopping']['missing'] for p in r['plans'])
