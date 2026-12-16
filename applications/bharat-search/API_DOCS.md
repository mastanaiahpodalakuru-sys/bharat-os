# Bharat Search API & Deployment Guide (Phase 1)

## 1. Local Development & Testing

```bash
cd applications/bharat-search/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: configure an authorized external search API key over HTTPS
export BHARAT_BRAVE_API_KEY="your-key-here"
# Or Google Custom Search JSON API:
# export BHARAT_GOOGLE_API_KEY="your-key"
# export BHARAT_GOOGLE_CX="your-cx"

# Optional: connect PostgreSQL (otherwise uses local SQLite fallback)
# export BHARAT_SEARCH_DATABASE_URL="postgresql://bharat:secret@localhost:5432/bharat_search"

uvicorn backend.app:app --host 127.0.0.1 --port 8080
```

Run tests:
```bash
cd applications/bharat-search
pytest tests/
```

---

## 2. REST API Endpoints

* `GET /` — Responsive Bharat Search web UI
* `GET /api/v1/health` — Service health status
* `GET /api/v1/providers` — List configured providers, disclosures, and 10 supported categories
* `GET /api/v1/search?q=...&category=all&lang=en-IN&safe_search=moderate&incognito=false` — Unified search endpoint
* `GET /api/v1/suggest?q=...` — Autocomplete query suggestions
* `GET /api/v1/preferences` & `PUT /api/v1/preferences` — Language, region, safe search, provider, and opt-out history toggle
* `GET /api/v1/history` & `DELETE /api/v1/history` — Read or clear search history
