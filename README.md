# Fashionate
**Dress with intention.** A working local-first fashion discovery and styling MVP for Kalyan-4406/Fashionate.

## Run locally
Install Python 3.11 or newer. From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On macOS/Linux activate with `source .venv/bin/activate` instead. Open http://127.0.0.1:8000. API documentation: http://127.0.0.1:8000/docs. Run `python -m pytest -q` and `node --check web/app.js` (Node is optional for syntax checking).

## Features
- Clothing image upload and local color estimation, with manual category/color correction.
- Optional vision-capable LLM recognition and AI outfit planning (requires configuration and opt-in). Without keys, the rule-based stylist uses occasion, style and garment attributes; it does not interpret free text.
- Three outfit suggestions with accessory and shoe pairings, shopping subtotals and budget constraints.
- Catalog search by garment attributes, same-catalog-item offer comparison, and separate optional live shopping search. The bundled catalog is fictional and uses illustrations, not real retailer product photos.
- Browser-local style profile, wardrobe and lookbook. Owned pieces are prioritized and excluded from purchase cost.
- Responsive HTML/CSS/JavaScript frontend and FastAPI backend, API tests, Dockerfile and GitHub Actions workflow.

## Optional providers
Copy `.env.example` to `.env`; never commit it. Configure `OPENAI_API_KEY` and `OPENAI_MODEL` for an account-accessible multimodal model that supports Chat Completions JSON mode. Use the AI checkbox to opt in to sending the selected photo (resized, metadata removed) and styling details to the configured provider. No uploaded photos are intentionally persisted by the application. `SERPAPI_KEY` enables separate web shopping results; review provider terms and retailer policies before commercial use. `CATALOG_PATH` enables an authorized local catalog; see `docs/catalog.md`. External services have not been tested against live credentials. Demo offers are fictional, not real prices.

## Architecture
`web/` is the responsive single-page interface; `app/main.py` exposes API routes; `vision.py` handles image decoding and optional model calls; `styling.py` creates structured outfit plans; `catalog.py` normalizes catalog offers and queries optional search; `optimizer.py` uses a Pareto-frontier search to select items within budget. `data/demo_catalog.json` provides sample products. `tests/` exercises the API and business rules.

## Docker (optional)
`docker build -t fashionate .` then `docker run --rm -p 127.0.0.1:8000:8000 fashionate`. Add `--env-file .env` only if you have created it. Docker packaging is provided but not validated in this environment.

## Scope and limitations
This is a single-user local MVP, not a public production deployment. No cloud auth, cross-device sync, automated exact-product deduplication, visual embedding index, virtual try-on, native app or automatic retailer refresh has been implemented. Live search is text-based and returns unverified alternatives; authorized product feeds are required for real price comparisons and shoppable outfit suggestions. Product illustrations are schematic. Budget uses known shipping charges only; unknown shipping is explicitly flagged. Size availability is based on catalog fields and not a guarantee of fit. Local browser data can be cleared in My Style. Do not expose to the public internet before adding authentication, rate limits, request-size enforcement at a gateway, and data protection controls. See `docs/sprints.md`.
