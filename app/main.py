from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from app.config import ROOT, configured
from app.schemas import Category, Color, OutfitRequest
from app.vision import analyze, InvalidImage, MAX_BYTES
from app.styling import make_plans
from app.catalog import find_products, products, offers, live_search
from app.optimizer import optimize
app = FastAPI(title='Fashionate', version='0.5.0')
@app.get('/api/health')
def health():
    return {'status':'ok','vision_enabled':bool(configured('OPENAI_API_KEY') and configured('OPENAI_MODEL')),'shopping_enabled':bool(configured('SERPAPI_KEY'))}
@app.post('/api/analyze')
async def analyze_image(image:UploadFile=File(...), category:Category=Form('top'), use_ai:bool=Form(False)):
    try: return await analyze(await image.read(MAX_BYTES+1),category,use_ai)
    except InvalidImage as e: raise HTTPException(400,str(e)) from e
    finally: await image.close()
@app.post('/api/outfits')
async def outfits(request:OutfitRequest):
    plans,mode=await make_plans(request)
    return {'plans':[dict(p.model_dump(), shopping=optimize(p,request)) for p in plans],'mode':mode}
@app.get('/api/products')
def search_products(q:str=Query('',max_length=180),category:Category|None=None,color:Color|None=None):
    return {'products':find_products(q,category,color),'notice':'Catalog offers are provider-supplied; sample listings are not retailer inventory.'}
@app.get('/api/products/{product_id}/offers')
def compare(product_id:str):
    product=next((x for x in products() if x.id==product_id),None)
    if not product:raise HTTPException(404,'Product not found')
    return {'product':product,'offers':offers(product),'match':'demo' if product.source=='demo' else 'catalog identity supplied by provider'}
@app.get('/api/live-search')
async def search_live(q:str=Query(...,min_length=2,max_length=180)):
    return await live_search(q)
app.mount('/',  StaticFiles(directory=ROOT / 'web', html=True), name='web')
