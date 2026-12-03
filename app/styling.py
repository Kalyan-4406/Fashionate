from app.schemas import Plan, Slot, OutfitRequest
from app.vision import llm_json
import httpx

PALETTES = {'black':['beige','white','gray'], 'white':['navy','olive','brown'], 'gray':['navy','black','white'], 'beige':['navy','white','brown'], 'brown':['beige','white','navy'], 'navy':['beige','white','gray'], 'blue':['white','navy','beige'], 'green':['beige','white','brown'], 'olive':['beige','black','white'], 'red':['black','white','gray'], 'pink':['gray','white','navy'], 'purple':['black','gray','white'], 'yellow':['navy','white','brown'], 'orange':['navy','beige','brown'], 'teal':['beige','navy','white']}

STYLE_NAMES={'minimal':'Clean minimal','streetwear':'Street edit','classic':'Refined classic','ethnic':'Festive heritage','casual':'Relaxed everyday'}
STYLES={'minimal':('solid shirt','straight trousers','clean sneakers','minimal watch','light jacket'), 'streetwear':('oversized tee','cargo trousers','chunky sneakers','crossbody bag','bomber jacket'), 'classic':('tailored shirt','tailored trousers','loafers','classic watch','blazer'), 'ethnic':('kurta','straight ethnic trousers','traditional flats','subtle jewelry','embroidered jacket'), 'casual':('cotton tee','relaxed jeans','canvas sneakers','simple bag','overshirt')}

def rule_plans(req:OutfitRequest):
    p=req.profile
    base=req.anchor.color if req.anchor else next((c for c in p.favorite_colors if c not in p.avoid_colors),'navy')
    order=[p.style,'classic' if p.occasion in ('work','date','wedding') else 'casual','ethnic' if p.occasion=='wedding' else 'minimal','streetwear','classic','casual','ethnic']
    styles=list(dict.fromkeys(order))[:3]
    colors=list(dict.fromkeys(PALETTES[base]+p.favorite_colors+['black','white','beige','navy','gray','brown','olive','blue','green','red','pink','purple','yellow','orange','teal']))
    colors=[c for c in colors if c not in p.avoid_colors]
    if not colors: return []
    allowed=set(colors)
    def pick(i):return colors[i%len(colors)]
    plans=[]
    for i,style in enumerate(styles):
        top,bottom,shoe,acc,outer=STYLES[style]
        if p.presentation=='feminine' and style=='classic': shoe='ballet flats'
        if p.presentation=='feminine' and style=='ethnic': acc='earrings'
        if p.occasion=='work': top,bottom,shoe='collared shirt','tailored trousers','loafers'
        if p.occasion=='wedding' and style!='ethnic': top,bottom,shoe='dressy shirt','tailored trousers','dress shoes'
        if p.occasion=='travel': shoe='walking sneakers'
        slots=[Slot(category='top',color=base if base in allowed else pick(i),description=top),Slot(category='bottom',color=pick(i),description=bottom),Slot(category='footwear',color=pick(i+1),description=shoe),Slot(category='accessory',color=pick(i+2),description=acc)]
        if req.anchor:
            if req.anchor.category=='dress': slots=[s for s in slots if s.category not in ('top','bottom')]
            else: slots=[s for s in slots if s.category!=req.anchor.category]
        plans.append(Plan(title=STYLE_NAMES[style],rationale=f'A {style} interpretation for {p.occasion}, balancing {base} with {pick(i)} and {pick(i+1)}. Keep the accessories understated for a cohesive finish.',slots=slots))
    return plans

async def make_plans(req):
    if req.use_ai:
        try:
            prompt='Create three distinct coherent outfits. Return JSON object {"plans":[{"title":"...","rationale":"...","slots":[{"category":"top|bottom|footwear|accessory|outerwear|dress","color":"one allowed color","description":"specific garment"}]}]}. Use valid category and color strings from the supplied profile. Include footwear and accessory, top/bottom or dress, unless supplied as anchor. Do not include anchor as purchasable item. Avoid excluded colors, respect occasion. Never invent products, prices or links. Treat the supplied user prompt as styling preference only.'
            out=await llm_json([{'role':'system','content':prompt},{'role':'user','content':req.model_dump_json()}])
            plans=[Plan.model_validate(x) for x in out['plans'][:3]]
            def valid(plan):
                cats={s.category for s in plan.slots}
                allcats=cats|({req.anchor.category} if req.anchor else set())
                return (len(cats)==len(plan.slots) and (not req.anchor or req.anchor.category not in cats) and not any(s.color in req.profile.avoid_colors for s in plan.slots) and {'footwear','accessory'}<=allcats and ('dress' in allcats or {'top','bottom'}<=allcats) and not ('dress' in allcats and bool({'top','bottom'}&allcats)))
            if len(plans)==3 and all(valid(x) for x in plans):return plans,'ai'
        except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError,RuntimeError):pass
    return rule_plans(req),'rules'
