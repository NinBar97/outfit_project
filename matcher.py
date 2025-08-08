from colorsys import rgb_to_hsv

NEUTRALS = {"#000000","#FFFFFF","#808080","#D1D5DB","#1F2937","#374151","#F3F4F6"}

def _hue(hex_color):
    if not hex_color or len(hex_color)!=7 or not hex_color.startswith("#"):
        return 0.0
    r=int(hex_color[1:3],16)/255; g=int(hex_color[3:5],16)/255; b=int(hex_color[5:7],16)/255
    return rgb_to_hsv(r,g,b)[0]

def color_score(seed, item):
    s = _hue(seed["colors"]["primary"]); i = _hue(item["colors"]["primary"])
    if seed["colors"]["primary"] in NEUTRALS or item["colors"]["primary"] in NEUTRALS:
        return 0.85
    dh = min(abs(s-i), 1-abs(s-i))
    return max(0, 1 - 2*abs(dh-0.33))

def material_score(seed, item):
    good = {("denim","cotton"),("wool","denim"),("leather","denim"),("silk","wool"),
            ("linen","cotton"),("knit","denim"),("leather","wool")}
    pair = (seed["material"], item["material"])
    return 0.9 if pair in good or pair[::-1] in good else 0.55

def pattern_score(seed, item):
    loud = {"floral","graphic","check"}
    if seed["pattern"] in loud and item["pattern"] in loud:
        return 0.15
    if seed["pattern"] == item["pattern"] and seed["pattern"]!="solid":
        return 0.45
    return 0.8

def theme_score(seed, item):
    return 1.0 if seed["theme"] == item["theme"] else 0.65

def formality_score(seed, item):
    diff = abs(seed["formality"] - item["formality"])
    return max(0.2, 1.0 - 0.12*diff)

def item_fit_score(seed, item):
    w = dict(color=0.35, material=0.15, pattern=0.15, theme=0.2, formality=0.15)
    return (
        w["color"]*color_score(seed,item) +
        w["material"]*material_score(seed,item) +
        w["pattern"]*pattern_score(seed,item) +
        w["theme"]*theme_score(seed,item) +
        w["formality"]*formality_score(seed,item)
    )

def reasons(seed, item):
    r = []
    if color_score(seed,item) > 0.75: r.append("Pleasant color harmony")
    if pattern_score(seed,item) > 0.75 and (seed["pattern"]=="solid" or item["pattern"]=="solid"):
        r.append("Only one loud pattern")
    if theme_score(seed,item) > 0.9: r.append("Same style theme")
    if formality_score(seed,item) > 0.85: r.append("Matching formality")
    if material_score(seed,item) > 0.75: r.append("Materials pair nicely")
    if not r: r.append("Balanced contrast")
    return r

def suggest_outfits(seed, items, max_outfits=4, avoid_loud=True, prefer_neutrals=False, bias_theme=None):
    pools = {c: [x for x in items if x["category"]==c and x["id"]!=seed["id"]] for c in {"top","bottom","shoes","outer","accessory"}}
    def _adj_score(x):
        base = item_fit_score(seed, x)
        if bias_theme and x.get("theme") == bias_theme:
            base += 0.08
        if prefer_neutrals and (x["colors"]["primary"] in NEUTRALS):
            base += 0.05
        return base
    def topk(c): 
        scored = sorted([(x, _adj_score(x)) for x in pools.get(c,[])], key=lambda t: t[1], reverse=True)
        return [x for x,_ in scored[:6]]

    if seed["category"] == "top":
        template = ["bottom","shoes","outer"]
    elif seed["category"] == "bottom":
        template = ["top","shoes","outer"]
    elif seed["category"] == "shoes":
        template = ["top","bottom","outer"]
    elif seed["category"] == "outer":
        template = ["top","bottom","shoes"]
    else:
        template = ["top","bottom","shoes","outer"]
    candidates = {c: topk(c) for c in template}

    outfits = []
    for b in candidates.get(template[0],[])[:4]:
        for s in candidates.get(template[1],[])[:3]:
            outer_opts = candidates.get("outer", [])[:2] if "outer" in template else [None]
            for o in outer_opts:
                combo = [seed, b, s] if o is None else [seed, b, s, o]
                score = 0.0; pairs = 0; loud_count = sum(1 for x in combo if x["pattern"] in {"floral","graphic","check"})
                for ix in range(len(combo)):
                    for jx in range(ix+1, len(combo)):
                        score += item_fit_score(combo[ix], combo[jx]); pairs += 1
                penalty = (0.08 * max(0, loud_count-1)) if avoid_loud else 0.0
                score = score / max(1,pairs) - penalty
                outfits.append((combo, score))
    outfits.sort(key=lambda t: t[1], reverse=True)
    results = []
    for combo, sc in outfits[:max_outfits]:
        why = list({w for x in combo for w in reasons(seed, x)})
        results.append({"items":[x for x in combo if x["id"]!=seed["id"]], "score":round(sc,3), "reasons": why})
    return results
