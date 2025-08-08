
import json, os, csv, random, hashlib
from datetime import datetime
import streamlit as st
from matcher import suggest_outfits

st.set_page_config(page_title="Outfit · MVP", page_icon="👕", layout="wide")

EVENTS_PATH = "events.csv"

@st.cache_data
def load_items():
    with open("data/items.json","r") as f:
        return json.load(f)

def show_header():
    col1, col2 = st.columns([1,4])
    with col1:
        st.image("assets/00_logo.png", use_column_width=True)
    with col2:
        st.title("Outfit")
        st.caption("Find the pieces that click")

def fake_auth():
    if "user" not in st.session_state:
        st.session_state.user = None
    with st.sidebar:
        st.subheader("Sign in")
        if st.session_state.user:
            st.write(f"Signed in as **{st.session_state.user}**")
            if st.button("Sign out"):
                st.session_state.user = None
        else:
            email = st.text_input("Email (demo)", key="email_demo", placeholder="you@example.com")
            if st.button("Sign in (demo)") and email:
                st.session_state.user = email

def format_item(x):
    return f'{x["name"]} · {x["brand"]} · {x["category"]}'

NEUTRALS = {"#000000","#FFFFFF","#808080","#D1D5DB","#1F2937","#374151","#F3F4F6"}
PALETTE = [
    "#EF4444","#F59E0B","#10B981","#3B82F6","#8B5CF6","#EC4899","#06B6D4",
    "#22C55E","#A855F7","#F97316","#EAB308","#84CC16","#14B8A6","#60A5FA",
] + list(NEUTRALS)

def guess_category_from_url(url):
    u = url.lower()
    if any(k in u for k in ["sneaker","boot","oxford","sandal","loafer"]): return "shoes"
    if any(k in u for k in ["jacket","blazer","coat","parka","trench"]): return "outer"
    if any(k in u for k in ["jean","chino","trouser","skirt","short"]): return "bottom"
    if any(k in u for k in ["belt","scarf","beanie","cap","tie"]): return "accessory"
    return "top"

def guess_theme_from_url(url):
    u = url.lower()
    if any(k in u for k in ["work","office","blazer","oxford"]): return "classic"
    if any(k in u for k in ["street","biker","graphic","sneaker"]): return "street"
    if any(k in u for k in ["hike","utility","workwear","denim"]): return "workwear"
    if any(k in u for k in ["party","evening","silk","sequin","heel"]): return "party"
    if any(k in u for k in ["gym","sport","track","hoodie"]): return "athleisure"
    return random.choice(["classic","street","workwear","party","athleisure"])

def guess_color_from_url(url):
    u = url.lower()
    mapping = {"black":"#000000","white":"#FFFFFF","navy":"#1F2937","charcoal":"#374151","grey":"#808080","gray":"#808080","pink":"#EC4899","blue":"#3B82F6","green":"#10B981","red":"#EF4444","purple":"#8B5CF6","teal":"#06B6D4"}
    for k,v in mapping.items():
        if k in u: return v
    seed = int(hashlib.sha256(u.encode()).hexdigest(), 16)
    random.seed(seed)
    return random.choice(PALETTE)

def make_url_seed(url):
    cat = guess_category_from_url(url)
    theme = guess_theme_from_url(url)
    color = guess_color_from_url(url)
    name = f"URL Item ({cat})"
    brand = "URLBrand"
    item = {
        "id": f"url-{hashlib.md5(url.encode()).hexdigest()[:8]}",
        "name": name,
        "category": cat,
        "colors": {"primary": color, "secondary": "#D1D5DB"},
        "material": random.choice(["cotton","denim","wool","leather","linen","silk","knit","synthetic"]),
        "pattern": random.choice(["solid","stripe","check","floral","graphic"]),
        "theme": theme,
        "formality": random.randint(1,5),
        "season": random.choice(["SS","FW","all"]),
        "brand": brand,
        "price": round(random.uniform(19, 199), 2),
        "image_url": None
    }
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (512, 640), (255,255,255))
    d = ImageDraw.Draw(img)
    rgb = tuple(int(color[i:i+2], 16) for i in (1,3,5)) if color.startswith("#") else (220,220,220)
    d.rounded_rectangle([48, 64, 512-48, 640-140], radius=28, fill=rgb, outline=(0,0,0), width=2)
    d.rounded_rectangle([48, 640-120, 512-48, 640-64], radius=16, fill=(245,245,245), outline=(0,0,0), width=1)
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    except:
        font_big = None; font_small = None
    d.text((64, 640-110), f"{name} · {brand}", fill=(20,20,20), font=font_big)
    d.text((64, 640-72), color.upper(), fill=(80,80,80), font=font_small)
    path = f"assets/url_seed_{item['id']}.png"
    img.save(path)
    item["image_url"] = path
    return item

def log_event(kind, payload):
    row = {"ts": datetime.utcnow().isoformat(), "user": st.session_state.get("user") or "guest", "event": kind, "payload": json.dumps(payload)}
    header = ["ts","user","event","payload"]
    exists = os.path.exists(EVENTS_PATH)
    with open(EVENTS_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        if not exists:
            w.writeheader()
        w.writerow(row)

def main():
    show_header()
    fake_auth()
    items = load_items()

    st.write("### 1) Choose how to provide the starting piece")
    tab1, tab2, tab3 = st.tabs(["From Catalog", "Paste Product URL", "Upload Photo (placeholder)"])

    seed = None
    source = None

    with tab1:
        st.caption("Pick a seed garment from the dummy catalog")
        seed = st.selectbox("Seed garment", items, format_func=format_item, index=0, key="seed_cat")
        if st.button("Use selected catalog item", key="use_catalog"):
            source = "catalog"

    with tab2:
        url = st.text_input("Paste a product URL (fake parser)", placeholder="https://store.example.com/mens/navy-blazer-123")
        if st.button("Use this URL", key="use_url") and url:
            seed = make_url_seed(url)
            source = "url"
            st.success("Created a seed from the URL (fake).")
            st.image(seed["image_url"], use_column_width=True)

    with tab3:
        uploaded = st.file_uploader("Upload a garment photo (placeholder – no analysis yet)", type=["jpg","jpeg","png"])
        if uploaded is not None:
            st.image(uploaded, caption="Uploaded (no functionality yet)", use_column_width=True)
            if st.button("Use this photo (coming soon)", key="use_photo"):
                st.info("Photo-based analysis is not implemented yet.")

    st.divider()
    st.write("### 2) Options")

    colA, colB, colC = st.columns(3)
    with colA:
        occasion = st.selectbox("Occasion bias", ["None","Work/Classic","Street/Casual","Workwear","Party","Athleisure"], index=0)
    with colB:
        avoid_loud = st.toggle("Avoid loud-on-loud patterns", value=True)
    with colC:
        prefer_neutrals = st.toggle("Prefer neutral companions", value=False)

    bias_map = {
        "None": None,
        "Work/Classic": "classic",
        "Street/Casual": "street",
        "Workwear": "workwear",
        "Party": "party",
        "Athleisure": "athleisure"
    }
    bias_theme = bias_map[occasion]

    st.divider()
    st.write("### 3) Generate outfits")

    if st.button("Generate outfits", type="primary", disabled=(seed is None)):
        if seed is None:
            st.warning("Pick or create a seed first.")
            return
        log_event("generate_clicked", {"seed_id": seed.get("id"), "source": source or "catalog", "bias_theme": bias_theme, "avoid_loud": avoid_loud, "prefer_neutrals": prefer_neutrals})
        outfits = suggest_outfits(seed, items, avoid_loud=avoid_loud, prefer_neutrals=prefer_neutrals, bias_theme=bias_theme)
        if not outfits:
            st.info("No outfits could be generated. Try different options.")
        for idx, outfit in enumerate(outfits, 1):
            st.divider()
            st.subheader(f"Look {idx} — score {outfit['score']}")
            cols = st.columns(len(outfit["items"]))
            for c, it in zip(cols, outfit["items"]):
                with c:
                    st.image(it["image_url"], use_column_width=True)
                    st.caption(f'{it["name"]} · {it["brand"]} · {it["category"]}')
                    with st.expander("Details"):
                        st.write({
                            "color": it["colors"]["primary"],
                            "material": it["material"],
                            "pattern": it["pattern"],
                            "theme": it["theme"],
                            "formality": it["formality"]
                        })
            st.write("**Why this works:** ", ", ".join(outfit["reasons"]))
            if st.button("Save this look ♥", key=f"save_{idx}"):
                log_event("save_look", {"seed_id": seed.get("id"), "look_index": idx, "items": [x["id"] for x in outfit["items"]], "score": outfit["score"]})
                st.success("Saved (logged in events.csv).")

    st.divider()
    st.write("### About")
    st.write("This is a tiny rule-based prototype. Now with URL seed (fake), photo upload placeholder, options and simple event logging to `events.csv`.")

if __name__ == "__main__":
    main()
