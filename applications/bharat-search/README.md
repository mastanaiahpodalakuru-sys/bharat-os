# BHARAT SEARCH — Built-in Search Engine for BHARAT OS

**Owner:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Component Path:** `applications/bharat-search/`

---

## 1. Vision & Scope

**Bharat Search** is BHARAT OS's integrated, privacy-respecting search engine with India-first relevance, multilingual support, and modular search provider architecture.

### Development Rules (Strict Honesty & Compliance)
1. **Working Application Only:** Every phase must produce runnable, tested code—never UI-only mockups.
2. **Authorized Providers First:** Phase 1 starts with configurable, authorized/licensed search APIs (never unauthorized scraping).
3. **No False Index Claims:** Bharat Search will **not** claim an independent web index until Phase 4 crawling, OpenSearch indexing, and ranking are actually implemented and verified.
4. **Full Provider Configurability:** Users and administrators can swap or disable upstream providers and configure regional preferences in Bharat Settings.
5. **Privacy First:** Search history is opt-outable, never sold, transmitted strictly over HTTPS, and third-party providers are clearly disclosed in the UI.

---

## 2. Search Categories

* **All / Web**
* **Images**
* **Videos**
* **News**
* **Maps**
* **Shopping**
* **Jobs**
* **Education**
* **Government Services** (prioritizing verified `.gov.in` / `.nic.in` public portals)
* **Technology**

---

## 3. Development Phases

| Phase | Milestone | Scope | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Authorized Search API MVP | FastAPI backend, configurable provider adapter, Qt 6/QML or responsive UI, PostgreSQL schema, API docs, unit/integration tests | **Planned (Spec Defined)** |
| **Phase 2** | Indian Languages & Regional Search | English, Telugu, Hindi, Tamil, Kannada, Malayalam & additional Indian languages; regional bias (`en-IN`, state/language filters); voice input hook | Pending |
| **Phase 3** | Vertical Search Categories | Images, Videos, News, Maps, Shopping, Jobs, Education, Government Services, Technology via appropriate authorized providers | Pending |
| **Phase 4** | Bharat Crawler, Index & Ranking | Permission-respecting crawler (`robots.txt`), OpenSearch indexing, India-focused ranking & metadata storage | Pending |
| **Phase 5** | BHARAT OS Default Integration | Desktop search widget, desktop shortcut, Bharat Browser default search (only once operational), Settings provider selector | Pending |
