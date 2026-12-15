# BHARAT SEARCH — Technical Architecture

## 1. System Topology

```text
+-------------------------------------------------------------------+
|  Clients (BHARAT OS Desktop & Browser)                            |
|  - Qt 6 / QML Native Search App & Desktop Search Widget           |
|  - Responsive Web UI (served over HTTPS / localhost TLS)          |
|  - Voice Search Input Adapter (local/OS speech-to-text hook)      |
+---------------------------------+---------------------------------+
                                  | HTTPS / JSON (REST)
                                  v
+-------------------------------------------------------------------+
|  Bharat Search API (Python + FastAPI)                             |
|  - /api/v1/search          (unified category & regional search)   |
|  - /api/v1/suggest         (autocomplete & query suggestions)     |
|  - /api/v1/providers       (active provider disclosure & config)  |
|  - /api/v1/preferences     (language, region, safe-search, hist)  |
|  - /api/v1/history         (read/clear when history enabled)      |
+--------+---------------------+---------------------+--------------+
         |                     |                     |
         v                     v                     v
+-----------------+   +------------------+   +----------------------+
| Provider Router |   | PostgreSQL       |   | Redis (Optional)     |
| - Authorized    |   | - Preferences    |   | - Autocomplete cache |
|   Search APIs   |   | - Opt-in History |   | - Rate limiting      |
| - Gov.in Curated|   | - Provider Meta  |   | - Short TTL query    |
| - OpenSearch    |   | - Crawl Metadata |   |   response cache     |
|   (Phase 4)     |   +------------------+   +----------------------+
+-----------------+
```

---

## 2. Modular Provider Abstraction

Every upstream provider implements a standard Python interface (`SearchProvider` ABC):
* `provider_id`: unique key (e.g., `configured_web_api`, `bharat_opensearch`, `gov_in_directory`)
* `display_name` & `disclosure_notice`: shown transparently to the user whenever external APIs fulfill a query
* `supported_categories`: subset of `web, images, videos, news, maps, shopping, jobs, education, government, technology`
* `search(query, category, lang, region, safe_search, page) -> SearchResponse`
* `suggest(prefix, lang) -> list[str]`

This allows swapping providers via configuration/environment without rewriting frontend clients or API contracts.

---

## 3. Privacy & Security Controls

1. **Search History Control:** `history_enabled` boolean in user preferences (and per-query `incognito=true` flag). When disabled, **zero** query records are written to `search_history`.
2. **Minimal Data:** No cross-site tracking cookies, fingerprinting, or third-party ad brokers.
3. **Transport Security:** HTTPS enforced for all external provider calls and production API endpoints.
4. **Safe Search:** Explicit `safe_search` (`strict | moderate | off`) forwarded to providers and enforced in results filtering.
5. **Third-Party Disclosure:** Every API response includes `provider_used` and `disclosure` metadata so the UI clearly informs the user which provider answered the query.

---

## 4. Planned BHARAT OS Integration (Phase 5 Only After Operational Verification)

* **Desktop Shortcut & Launcher Entry:** `bharat-search.desktop` (`Meta + Space` or dedicated taskbar search entry).
* **Desktop Search Widget:** Plasma QML applet (`org.bharatos.searchwidget`) querying the local/configured FastAPI service.
* **Browser Integration:** Set as default search engine in Bharat Browser **only after** Phase 1–3 operational acceptance tests pass.
* **Provider Switcher in Bharat Settings:** Users can pick Bharat Search or an alternative search engine at any time.
