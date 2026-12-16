"""Bharat Search — FastAPI Backend (Phase 1 MVP)."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .providers import (
    CATEGORIES,
    BraveSearchProvider,
    CuratedIndiaDirectoryProvider,
    GoogleCSEProvider,
    select_provider,
)
from .storage import SearchStorage


app = FastAPI(
    title="Bharat Search API",
    version="0.1.0",
    description="Privacy-respecting, India-focused modular search backend for BHARAT OS.",
)

storage = SearchStorage()
WEB_INDEX = Path(__file__).resolve().parent.parent / "web" / "index.html"


class PreferencesUpdate(BaseModel):
    profile_id: str = "default"
    language_code: str = "en-IN"
    region_code: str = "IN"
    safe_search: Literal["strict", "moderate", "off"] = "moderate"
    history_enabled: bool = True
    default_provider: str = "curated_india_directory"


@app.get("/", response_class=HTMLResponse)
async def home() -> str:
    if WEB_INDEX.is_file():
        return WEB_INDEX.read_text(encoding="utf-8")
    return "<h1>Bharat Search API</h1><p>Open /docs for API specification.</p>"


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "bharat-search", "phase": "1"}


@app.get("/api/v1/providers")
async def list_providers() -> dict[str, object]:
    candidates = [BraveSearchProvider(), GoogleCSEProvider(), CuratedIndiaDirectoryProvider()]
    return {
        "providers": [
            {
                "key": p.provider_key,
                "name": p.display_name,
                "configured": p.is_configured(),
                "disclosure": p.disclosure_text,
            }
            for p in candidates
        ],
        "categories": CATEGORIES,
    }


@app.get("/api/v1/search")
async def search(
    q: str = Query(..., min_length=1, max_length=256),
    category: str = Query("all"),
    lang: str = Query("en-IN"),
    region: str = Query("IN"),
    safe_search: Literal["strict", "moderate", "off"] = Query("moderate"),
    provider: str | None = Query(None),
    incognito: bool = Query(False),
    profile_id: str = Query("default"),
) -> dict[str, object]:
    if category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unsupported category '{category}'")

    prefs = storage.get_preferences(profile_id)
    chosen = select_provider(provider or prefs.get("default_provider"))
    response = await chosen.search(
        query=q,
        category=category,
        language=lang,
        region=region,
        safe_search=safe_search,
    )
    if not incognito:
        storage.record_history(profile_id, q, category, lang, chosen.provider_key)
    return asdict(response)


@app.get("/api/v1/suggest")
async def suggest(
    q: str = Query("", max_length=128),
    lang: str = Query("en-IN"),
    provider: str | None = Query(None),
) -> dict[str, object]:
    chosen = select_provider(provider)
    items = await chosen.suggest(q, lang)
    return {"query": q, "suggestions": items, "provider": chosen.display_name}


@app.get("/api/v1/preferences")
async def get_preferences(profile_id: str = Query("default")) -> dict[str, object]:
    return storage.get_preferences(profile_id)


@app.put("/api/v1/preferences")
async def update_preferences(body: PreferencesUpdate) -> dict[str, object]:
    return storage.save_preferences(body.model_dump())


@app.get("/api/v1/history")
async def get_history(profile_id: str = Query("default")) -> dict[str, object]:
    return {"history": storage.get_history(profile_id)}


@app.delete("/api/v1/history")
async def delete_history(profile_id: str = Query("default")) -> dict[str, str]:
    storage.clear_history(profile_id)
    return {"status": "cleared"}
