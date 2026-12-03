import base64, colorsys, io, json
from PIL import Image, ImageOps, UnidentifiedImageError
import httpx
from app.config import configured
from app.schemas import Garment

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 20_000_000
PALETTE = {'black':(25,25,25),'white':(242,242,242),'gray':(125,125,125),'beige':(218,198,157),'brown':(118,75,45),'navy':(29,42,78),'blue':(52,107,180),'green':(62,126,65),'olive':(112,117,65),'red':(194,48,48),'pink':(228,141,170),'purple':(129,79,155),'yellow':(228,195,47),'orange':(222,123,49),'teal':(41,133,132)}

class InvalidImage(ValueError): pass

def decode_image(data: bytes):
    if not data or len(data)>MAX_BYTES: raise InvalidImage('Choose an image smaller than 8 MB.')
    try:
        with Image.open(io.BytesIO(data)) as original:
            if original.format not in ('JPEG','PNG','WEBP'): raise InvalidImage('Use a JPEG, PNG or WebP image.')
            if original.width*original.height>MAX_PIXELS: raise InvalidImage('Image resolution is too large.')
            original = ImageOps.exif_transpose(original)
            original.thumbnail((768,768))
            rgba = original.convert('RGBA')
            white=Image.new('RGBA',rgba.size,'white'); white.alpha_composite(rgba)
            return white.convert('RGB')
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as e:
        raise InvalidImage('The file is not a valid supported image.') from e

def dominant_color(image):
    w,h=image.size
    crop=image.crop((w//5,h//5,max(w//5+1,4*w//5),max(h//5+1,4*h//5)))
    crop.thumbnail((100,100))
    colors=crop.quantize(colors=8).convert('RGB').getcolors(10000) or []
    # White backdrop is often dominant: prefer a substantial non-white region if present.
    colors=sorted(colors,reverse=True)
    total=sum(n for n,_ in colors)
    chosen=next((rgb for n,rgb in colors if min(rgb)<225 and n>=total*.12), colors[0][1] if colors else (125,125,125))
    return min(PALETTE,key=lambda c:sum((a-b)**2 for a,b in zip(chosen,PALETTE[c])))

async def llm_json(messages):
    key,model=configured('OPENAI_API_KEY'),configured('OPENAI_MODEL')
    if not key or not model: raise RuntimeError('AI not configured')
    base=configured('OPENAI_BASE_URL') or 'https://api.openai.com/v1'
    async with httpx.AsyncClient(timeout=25) as client:
        response=await client.post(base.rstrip('/')+'/chat/completions',headers={'Authorization':f'Bearer {key}'},json={'model':model,'messages':messages,'response_format':{'type':'json_object'}})
        response.raise_for_status()
    return json.loads(response.json()['choices'][0]['message']['content'])

async def analyze(data, category, use_ai=False):
    image=decode_image(data)
    fallback={'garment':{'category':category,'color':dominant_color(image),'description':''},'mode':'color_estimate','notice':'Color estimated from the center of the photo. Select the garment category and correct the color if needed.'}
    if not use_ai: return fallback
    try:
        buf=io.BytesIO(); image.save(buf,format='JPEG',quality=85)
        encoded=base64.b64encode(buf.getvalue()).decode()
        prompt=f'Identify the main garment. Return JSON with category one of top,bottom,footwear,accessory,outerwear,dress; color one of {list(PALETTE)}; description <=180 characters. Do not infer identity, body or brand. If uncertain describe only visible features.'
        result=await llm_json([{'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+encoded}}]}])
        return {'garment':Garment.model_validate(result).model_dump(),'mode':'vision_ai','notice':'AI estimate; check category and color.'}
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError,RuntimeError):
        fallback['notice']='AI unavailable. '+fallback['notice']; return fallback
