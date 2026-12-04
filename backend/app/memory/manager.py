"""
Persistent local memory (spec sections 27-28). SQLite-backed key/value
store for aliases, preferences, and project locations. Never stores
credentials -- callers are responsible for keeping secrets out of value.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS memory (
    category TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    embedding BLOB,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (category, key)
);
"""

# Categories per spec section 27.
CATEGORY_PREFERENCE = "preference"
CATEGORY_PROJECT_ALIAS = "project_alias"
CATEGORY_APP_ALIAS = "app_alias"
CATEGORY_FOLDER_ALIAS = "folder_alias"


@dataclass
class MemoryEntry:
    category: str
    key: str
    value: str
    updated_at: str


class MemoryManager:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db_path = db_path
        with self._connect() as conn:
            conn.execute(SCHEMA)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self._db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def remember(self, category: str, key: str, value: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memory (category, key, value, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(category, key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (category, key.lower().strip(), value, now),
            )

    def recall(self, category: str, key: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM memory WHERE category = ? AND key = ?",
                (category, key.lower().strip()),
            ).fetchone()
        return row[0] if row else None

    def forget(self, category: str, key: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM memory WHERE category = ? AND key = ?",
                (category, key.lower().strip()),
            )
        return cur.rowcount > 0

    def list_category(self, category: str) -> list[MemoryEntry]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT category, key, value, updated_at FROM memory WHERE category = ? ORDER BY key",
                (category,),
            ).fetchall()
        return [MemoryEntry(*r) for r in rows]

    def search(self, query: str) -> list[MemoryEntry]:
        like = f"%{query.lower()}%"
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT category, key, value, updated_at FROM memory "
                "WHERE lower(key) LIKE ? OR lower(value) LIKE ? ORDER BY category, key",
                (like, like),
            ).fetchall()
        return [MemoryEntry(*r) for r in rows]

    async def semantic_search(self, query: str, limit: int = 5) -> list[MemoryEntry]:
        """Perform semantic search using nemotron-3-embed-1b. (Spec section 8 & 38)"""
        from app.llm.embedding import EmbeddingProvider
        from app.core.config import config
        import json
        import math

        if not config.embedding.api_key:
            return self.search(query) # Fallback to literal search
            
        provider = EmbeddingProvider(config.embedding.api_key)
        try:
            query_emb = await provider.get_embedding(query)
        except Exception:
            return self.search(query)

        def cosine_sim(a, b):
            dot = sum(x*y for x, y in zip(a, b))
            mag_a = math.sqrt(sum(x*x for x in a))
            mag_b = math.sqrt(sum(x*x for x in b))
            if mag_a * mag_b == 0: return 0
            return dot / (mag_a * mag_b)

        results = []
        with self._connect() as conn:
            rows = conn.execute("SELECT category, key, value, embedding, updated_at FROM memory").fetchall()
            for r in rows:
                cat, key, val, emb_blob, updated_at = r
                if not emb_blob:
                    continue
                try:
                    emb = json.loads(emb_blob)
                    sim = sum(x*y for x, y in zip(query_emb, emb)) # Simplified, assume normalized
                    results.append((sim, MemoryEntry(cat, key, val, updated_at)))
                except Exception:
                    pass
        
        results.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in results[:limit]]

    async def remember_semantic(self, category: str, key: str, value: str) -> None:
        """Remember item and calculate embedding."""
        from app.llm.embedding import EmbeddingProvider
        from app.core.config import config
        import json
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        emb_blob = None
        
        if config.embedding.api_key:
            try:
                provider = EmbeddingProvider(config.embedding.api_key)
                emb = await provider.get_embedding(f"{key}: {value}")
                emb_blob = json.dumps(emb)
            except Exception as e:
                import logging
                logging.getLogger("nova.memory").warning("Embedding failed: %s", e)

        with self._connect() as conn:
            if emb_blob:
                conn.execute(
                    "INSERT INTO memory (category, key, value, embedding, updated_at) VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(category, key) DO UPDATE SET value=excluded.value, embedding=excluded.embedding, updated_at=excluded.updated_at",
                    (category, key.lower().strip(), value, emb_blob, now),
                )
            else:
                self.remember(category, key, value)
