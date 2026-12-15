-- BHARAT SEARCH — Initial PostgreSQL Schema (Draft for Bharat Search Phase 1)
-- Stores provider metadata, user preferences, opt-in search history, and Phase 4 crawl/index metadata.

CREATE TABLE IF NOT EXISTS search_providers (
    id              SERIAL PRIMARY KEY,
    provider_key    VARCHAR(64) UNIQUE NOT NULL,
    display_name    VARCHAR(128) NOT NULL,
    provider_type   VARCHAR(32) NOT NULL, -- 'external_api', 'opensearch', 'curated_gov'
    disclosure_text TEXT NOT NULL,
    base_url        TEXT,
    is_enabled      BOOLEAN NOT NULL DEFAULT TRUE,
    priority        INTEGER NOT NULL DEFAULT 100,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS search_preferences (
    profile_id       VARCHAR(64) PRIMARY KEY, -- local desktop profile or anonymous local UUID
    language_code    VARCHAR(16) NOT NULL DEFAULT 'en-IN',
    region_code      VARCHAR(16) NOT NULL DEFAULT 'IN',
    safe_search      VARCHAR(16) NOT NULL DEFAULT 'moderate', -- 'strict', 'moderate', 'off'
    history_enabled  BOOLEAN NOT NULL DEFAULT TRUE,
    default_provider VARCHAR(64) REFERENCES search_providers(provider_key),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS search_history (
    id              BIGSERIAL PRIMARY KEY,
    profile_id      VARCHAR(64) NOT NULL REFERENCES search_preferences(profile_id) ON DELETE CASCADE,
    query_text      TEXT NOT NULL,
    category        VARCHAR(32) NOT NULL DEFAULT 'web',
    language_code   VARCHAR(16) NOT NULL DEFAULT 'en-IN',
    provider_key    VARCHAR(64),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_search_history_profile_time
    ON search_history (profile_id, created_at DESC);

-- Phase 4: Crawl & OpenSearch Index Metadata (unused until crawler is implemented)
CREATE TABLE IF NOT EXISTS crawler_sources (
    id              SERIAL PRIMARY KEY,
    domain          VARCHAR(255) UNIQUE NOT NULL,
    category        VARCHAR(32) NOT NULL, -- e.g., 'government', 'education', 'news'
    robots_allowed  BOOLEAN NOT NULL DEFAULT FALSE,
    last_checked_at TIMESTAMPTZ,
    is_indian_focus BOOLEAN NOT NULL DEFAULT TRUE
);
