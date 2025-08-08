# Outfit · Streamlit MVP

A tiny, rule-based outfit suggester you can run locally.

## Quickstart
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Then open the local URL Streamlit prints.

## What it does
- Pick a seed garment from a dummy catalog
- Generates 3–4 matching outfits using color/material/pattern/theme/formality rules
- Shows reasons like “Only one loud pattern” or “Matching formality”

## Next steps
- Replace dummy images with real garment shots
- Add URL/photo input and run the same matcher
- Log clicks/saves; move data to Postgres (Supabase)
- Swap matcher for CLIP/embedding-based similarity
