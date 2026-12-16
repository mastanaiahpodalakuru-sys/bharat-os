"""Preferences & opt-out search history storage for Bharat Search.

Uses PostgreSQL (matching db/schema.sql) when BHARAT_SEARCH_DATABASE_URL is configured,
with a clean local SQLite fallback for single-user desktop runs.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any


class SearchStorage:
    def __init__(self, sqlite_path: Path | None = None) -> None:
        self.pg_dsn = os.environ.get("BHARAT_SEARCH_DATABASE_URL", "").strip()
        if sqlite_path is None:
            sqlite_path = Path.home() / ".local" / "share" / "bharatos" / "bharat_search.db"
        self.sqlite_path = sqlite_path
        if not self.pg_dsn:
            self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_sqlite()

    def _sqlite_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self) -> None:
        with self._sqlite_conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS search_preferences (
                    profile_id TEXT PRIMARY KEY,
                    language_code TEXT NOT NULL DEFAULT 'en-IN',
                    region_code TEXT NOT NULL DEFAULT 'IN',
                    safe_search TEXT NOT NULL DEFAULT 'moderate',
                    history_enabled INTEGER NOT NULL DEFAULT 1,
                    default_provider TEXT NOT NULL DEFAULT 'curated_india_directory'
                );
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'all',
                    language_code TEXT NOT NULL DEFAULT 'en-IN',
                    provider_key TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def get_preferences(self, profile_id: str = "default") -> dict[str, Any]:
        if self.pg_dsn:
            import psycopg

            with psycopg.connect(self.pg_dsn) as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT language_code, region_code, safe_search, history_enabled, COALESCE(default_provider, 'curated_india_directory') "
                    "FROM search_preferences WHERE profile_id = %s",
                    (profile_id,),
                )
                row = cur.fetchone()
                if row:
                    return {
                        "profile_id": profile_id,
                        "language_code": row[0],
                        "region_code": row[1],
                        "safe_search": row[2],
                        "history_enabled": bool(row[3]),
                        "default_provider": row[4],
                    }
        else:
            with self._sqlite_conn() as conn:
                row = conn.execute(
                    "SELECT * FROM search_preferences WHERE profile_id = ?",
                    (profile_id,),
                ).fetchone()
                if row:
                    return {
                        "profile_id": row["profile_id"],
                        "language_code": row["language_code"],
                        "region_code": row["region_code"],
                        "safe_search": row["safe_search"],
                        "history_enabled": bool(row["history_enabled"]),
                        "default_provider": row["default_provider"],
                    }
        return {
            "profile_id": profile_id,
            "language_code": "en-IN",
            "region_code": "IN",
            "safe_search": "moderate",
            "history_enabled": True,
            "default_provider": "curated_india_directory",
        }

    def save_preferences(self, prefs: dict[str, Any]) -> dict[str, Any]:
        pid = prefs.get("profile_id", "default")
        lang = prefs.get("language_code", "en-IN")
        reg = prefs.get("region_code", "IN")
        safe = prefs.get("safe_search", "moderate")
        hist = bool(prefs.get("history_enabled", True))
        prov = prefs.get("default_provider", "curated_india_directory")

        if self.pg_dsn:
            import psycopg

            with psycopg.connect(self.pg_dsn) as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO search_preferences (profile_id, language_code, region_code, safe_search, history_enabled, default_provider)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (profile_id) DO UPDATE SET
                        language_code = EXCLUDED.language_code,
                        region_code = EXCLUDED.region_code,
                        safe_search = EXCLUDED.safe_search,
                        history_enabled = EXCLUDED.history_enabled,
                        default_provider = EXCLUDED.default_provider,
                        updated_at = NOW()
                    """,
                    (pid, lang, reg, safe, hist, prov),
                )
        else:
            with self._sqlite_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO search_preferences (profile_id, language_code, region_code, safe_search, history_enabled, default_provider)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT (profile_id) DO UPDATE SET
                        language_code = excluded.language_code,
                        region_code = excluded.region_code,
                        safe_search = excluded.safe_search,
                        history_enabled = excluded.history_enabled,
                        default_provider = excluded.default_provider
                    """,
                    (pid, lang, reg, safe, int(hist), prov),
                )
        return self.get_preferences(pid)

    def record_history(
        self,
        profile_id: str,
        query_text: str,
        category: str,
        language_code: str,
        provider_key: str,
    ) -> None:
        prefs = self.get_preferences(profile_id)
        if not prefs["history_enabled"]:
            return
        if self.pg_dsn:
            import psycopg

            with psycopg.connect(self.pg_dsn) as conn, conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO search_history (profile_id, query_text, category, language_code, provider_key) VALUES (%s, %s, %s, %s, %s)",
                    (profile_id, query_text, category, language_code, provider_key),
                )
        else:
            with self._sqlite_conn() as conn:
                conn.execute(
                    "INSERT INTO search_history (profile_id, query_text, category, language_code, provider_key) VALUES (?, ?, ?, ?, ?)",
                    (profile_id, query_text, category, language_code, provider_key),
                )

    def get_history(self, profile_id: str = "default", limit: int = 20) -> list[dict[str, Any]]:
        if self.pg_dsn:
            import psycopg

            with psycopg.connect(self.pg_dsn) as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT query_text, category, language_code, provider_key, created_at::text "
                    "FROM search_history WHERE profile_id = %s ORDER BY created_at DESC LIMIT %s",
                    (profile_id, limit),
                )
                return [
                    {"query": r[0], "category": r[1], "language": r[2], "provider": r[3], "created_at": r[4]}
                    for r in cur.fetchall()
                ]
        with self._sqlite_conn() as conn:
            rows = conn.execute(
                "SELECT query_text, category, language_code, provider_key, created_at "
                "FROM search_history WHERE profile_id = ? ORDER BY id DESC LIMIT ?",
                (profile_id, limit),
            ).fetchall()
            return [
                {
                    "query": r["query_text"],
                    "category": r["category"],
                    "language": r["language_code"],
                    "provider": r["provider_key"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    def clear_history(self, profile_id: str = "default") -> None:
        if self.pg_dsn:
            import psycopg

            with psycopg.connect(self.pg_dsn) as conn, conn.cursor() as cur:
                cur.execute("DELETE FROM search_history WHERE profile_id = %s", (profile_id,))
        else:
            with self._sqlite_conn() as conn:
                conn.execute("DELETE FROM search_history WHERE profile_id = ?", (profile_id,))
