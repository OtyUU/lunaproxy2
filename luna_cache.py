from __future__ import annotations

import sqlite3
from pathlib import Path
from urllib.parse import quote

from models import CacheEntry, SessionStats


class LunaCache:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _build_uri(self) -> str:
        if self.db_path.startswith("file:"):
            if "mode=ro" in self.db_path:
                return self.db_path
            sep = "&" if "?" in self.db_path else "?"
            return f"{self.db_path}{sep}mode=ro"

        raw = self.db_path
        normalized = raw.replace("\\", "/")

        try:
            p = Path(normalized)
            if p.exists():
                normalized = str(p.expanduser().resolve()).replace("\\", "/")
        except Exception:
            pass

        return f"file:{quote(normalized)}?mode=ro"

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._build_uri(), uri=True)
        conn.row_factory = sqlite3.Row
        return conn

    def get_max_rowid(self) -> int:
        with self._connect() as conn:
            cursor = conn.execute("SELECT MAX(rowid) FROM cache")
            result = cursor.fetchone()[0]
            return int(result) if result else 0

    def count_after_rowid(self, start_rowid: int) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM cache WHERE rowid > ?",
                (start_rowid,),
            )
            return int(cursor.fetchone()[0])

    def read_after_rowid(self, start_rowid: int, limit: int) -> list[CacheEntry]:
        if limit <= 0:
            return []

        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT rowid, source, trans
                FROM cache
                WHERE rowid > ?
                ORDER BY rowid DESC
                LIMIT ?
                """,
                (start_rowid, limit),
            )

            rows = cursor.fetchall()
            return [
                CacheEntry(rowid=int(r["rowid"]), source=r["source"], trans=r["trans"])
                for r in reversed(rows)
            ]

    def get_session_stats(self, start_rowid: int) -> SessionStats:
        return SessionStats(
            total_lines_in_db=self.get_max_rowid(),
            lines_in_session=self.count_after_rowid(start_rowid),
            checkpoint_rowid=start_rowid,
        )
