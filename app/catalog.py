from pathlib import Path
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit
import json
import httpx
from pydantic import BaseModel, Field, field_validator
from app.config import configured, ROOT
from app.schemas import Category, Color, Slot

class Offer(BaseModel):
    retailer: str = Field(min_length=1,max_length=100)
    price: int = Field(ge=0,le=10000000)
    url: str | None = None
    available: bool = True
    shipping: int | None = Field(default=None,ge=0)
    checked_at: str | None = None
    @field_validator('url')
    @classmethod
    def safe_url(cls,value):
        if value and (urlsplit(value).scheme!='https' or not urlsplit(value).hostname): raise ValueError('Offer URL must use HTTPS')
        return value

class Product(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    name: str = Field(min_length=1,max_length=180)
    category: Category
    color: Color
    sizes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    brand: str = ''
    style_code: str = ''
    variant: str = ''
    offers: list[Offer] = Field(min_length=1)
    source: Literal['demo','catalog'] = 'catalog'

@lru_cache(maxsize=4)
def _load(path,modified):
    payload=json.loads(Path(path).read_text())
    items=[Product.model_validate(x) for x in payload]
    if len({x.id for x in items})!=len(items):raise ValueError('Duplicate product IDs')
    return items

def products():
    path=Path(configured('CATALOG_PATH') or ROOT/'data/demo_catalog.json')
    return _load(str(path),path.stat().st_mtime_ns)

def effective_cost(offer):return offer.price+(offer.shipping or 0)

def offers(product):return sorted((x for x in product.offers if x.available),key=lambda x:(effective_cost(x),x.retailer))

def item_matches(slot:Slot, size='', limit=12):
    tokens=set(slot.description.lower().split())
    candidates=[]
    for product in products():
        if product.category!=slot.category or product.color!=slot.color or not offers(product):continue
        # Unknown sizing must not be treated as a verified fit.
        if size and size.casefold() not in {x.casefold() for x in product.sizes}:continue
        score=len(tokens & set((product.name.lower()+' '+' '.join(product.tags)).split()))
        candidates.append((score,product))
    return sorted(candidates,key=lambda x:(-x[0],effective_cost(offers(x[1])[0]),x[1].id))[:limit]

def find_products(query='',category=None,color=None,limit=30):
    terms=set(query.lower().split())
    result=[]
    for p in products():
        if category and p.category!=category or color and p.color!=color or not offers(p):continue
        haystack=(p.name+' '+p.brand+' '+p.color+' '+p.category+' '+' '.join(p.tags)).lower()
        score=sum(term in haystack for term in terms)
        if terms and score==0:continue
        result.append((score,p))
    return [p for _,p in sorted(result,key=lambda x:(-x[0],effective_cost(offers(x[1])[0]),x[1].id))[:limit]]

async def live_search(query):
    key=configured('SERPAPI_KEY')
    if not key:return {'mode':'unavailable','notice':'Live shopping requires a configured SERPAPI_KEY.','results':[]}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r=await client.get('https://serpapi.com/search.json',params={'engine':'google_shopping','q':query,'gl':'in','hl':'en','api_key':key})
            r.raise_for_status(); data=r.json()
        if data.get('error'):raise ValueError('Provider error')
        result=[]
        for entry in data.get('shopping_results',[])[:25]:
            url=entry.get('product_link') or entry.get('link') or ''
            if not isinstance(url,str) or urlsplit(url).scheme!='https' or not urlsplit(url).hostname:url=None
            result.append({'title':str(entry.get('title',''))[:250],'retailer':str(entry.get('source','Unknown'))[:100],'price_display':str(entry.get('price','Price unavailable'))[:100],'url':url,'match':'unverified alternative'})
        return {'mode':'live_search','notice':'Search listings are unverified alternatives, not exact matches. Confirm price, delivery and availability on the retailer site.','results':result}
    except (httpx.HTTPError,ValueError,TypeError):return {'mode':'unavailable','notice':'Shopping search is temporarily unavailable.','results':[]}
