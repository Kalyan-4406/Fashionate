from app.catalog import item_matches, offers, effective_cost

def optimize(plan,request):
    states=[(0,0,[])]
    missing=[]
    for slot in plan.slots:
        owned=next((g for g in request.wardrobe if g.category==slot.category and g.color==slot.color and g!=request.anchor),None)
        if owned:
            choices=[(0,10,{'slot':slot.model_dump(),'owned':True,'product':None,'cost':0,'description':owned.description or f'{owned.color} {owned.category}'})]
        else:
            size=request.profile.shoe_size if slot.category=='footwear' else request.profile.clothing_size if slot.category in ('top','bottom','outerwear','dress') else ''
            choices=[]
            for score,product in item_matches(slot,size):
                offer=offers(product)[0]
                choices.append((effective_cost(offer),score,{'slot':slot.model_dump(),'owned':False,'product':product.model_dump(),'offer':offer.model_dump(),'cost':effective_cost(offer)}))
        if not choices:
            missing.append(slot.category);continue
        expanded=[(cost+delta,score+quality,items+[item]) for cost,score,items in states for delta,quality,item in choices if cost+delta<=request.profile.budget]
        if not expanded:return {'status':'over_budget','total':None,'items':[],'missing':missing,'notice':'No complete combination fits this budget. Raise the budget or add wardrobe items.'}
        # Pareto frontier: discard states that are costlier and no better in relevance.
        frontier=[];best=-1
        for state in sorted(expanded,key=lambda x:(x[0],-x[1])):
            if state[1]>best:frontier.append(state);best=state[1]
        states=frontier
    cost,score,items=min(states,key=lambda x:(-x[1],x[0]))
    unknown_shipping=any(not item['owned'] and item['offer']['shipping'] is None for item in items)
    return {'status':'partial' if missing else 'complete','total':cost,'items':items,'missing':missing,'shipping_unknown':unknown_shipping,'notice':'Demo catalog prices are illustrative. Confirm shipping and stock for real offers.'}
