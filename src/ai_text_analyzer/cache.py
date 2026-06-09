import hashlib
import json
import logging
import os
import sqlite3
import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .config import AnalyzerConfig
from .models import AnalysisResult


logger = logging.getLogger("ai_text_analyzer.cache")

_DEFAULT_CACHE_DIR = Path.home() / ".cache" / "ai-text-analyzer"


def _config_fingerprint(config: AnalyzerConfig) -> str:
    relevant = {
        "min_token_len": config.min_token_len,
        "min_freq": config.min_freq,
        "top_n": config.top_n,
        "enable_persian_stemming": config.enable_persian_stemming,
        "enable_hazm_lemmatization": config.enable_hazm_lemmatization,
        "domain": config.domain,
        "parallel_workers": config.parallel_workers,
        "ocr_enabled": config.ocr_enabled,
        "ocr_engine": config.ocr_engine,
        "ocr_language": config.ocr_language,
        "ocr_dpi": config.ocr_dpi,
        "stopwords_path": config.stopwords_path,
    }
    return hashlib.sha256(
        json.dumps(relevant, sort_keys=True, ensure_ascii=False).encode(),
    ).hexdigest()


def _file_fingerprint(path: Path) -> str:
    st = path.stat()
    hasher = hashlib.sha256()
    hasher.update(str(path.resolve()).encode())
    hasher.update(str(st.st_mtime).encode())
    hasher.update(str(st.st_size).encode())

    if st.st_size < 10 * 1024 * 1024:
        hasher.update(path.read_bytes())
    else:
        with path.open("rb") as f:
            hasher.update(f.read(4096))
            f.seek(max(0, st.st_size - 4096))
            hasher.update(f.read(4096))

    return hasher.hexdigest()


def _result_to_json(result: AnalysisResult) -> str:
    return json.dumps(asdict(result), ensure_ascii=False)


def _result_from_json(data: str) -> AnalysisResult | None:
    try:
        raw = json.loads(data)
        tokens = [(t[0], t[1]) for t in raw["tokens"]]
        return AnalysisResult(
            tokens=tokens,
            total_tokens=raw["total_tokens"],
            source_lines=raw.get("source_lines", 0),
            bytes_read=raw.get("bytes_read", 0),
        )
    except (json.JSONDecodeError, KeyError, TypeError):
        return None


class CacheProvider:
    def __init__(
        self,
        cache_dir: str | None = None,
        max_entries: int = 1000,
    ) -> None:
        self._lock = threading.Lock()
        self._max_entries = max_entries
        cache_path = Path(cache_dir) if cache_dir else _DEFAULT_CACHE_DIR
        cache_path.mkdir(parents=True, exist_ok=True)
        self._db_path = cache_path / "cache.db"
        self._conn: sqlite3.Connection | None = None
        self._init_db()

    @property
    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(
                str(self._db_path),
                timeout=5,
                check_same_thread=False,
            )
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
        return self._conn

    def _init_db(self) -> None:
        with self._lock:
            self._connection.execute(
                """CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    result_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    hit_count INTEGER DEFAULT 1,
                    file_path TEXT,
                    file_size INTEGER,
                    last_accessed REAL
                )""",
            )
            self._connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_file_path ON cache(file_path)",
            )
            self._connection.commit()

    def _make_key(self, path: Path, config: AnalyzerConfig) -> str:
        cf = _config_fingerprint(config)
        ff = _file_fingerprint(path)
        return hashlib.sha256(f"{cf}:{ff}".encode()).hexdigest()

    def get(self, path: Path, config: AnalyzerConfig) -> AnalysisResult | None:
        key = self._make_key(path, config)

        with self._lock:
            row = self._connection.execute(
                "SELECT result_json FROM cache WHERE key = ?",
                (key,),
            ).fetchone()

        if row is None:
            return None

        result = _result_from_json(row[0])
        if result is None:
            self._invalidate_key(key)
            return None

        with self._lock:
            self._connection.execute(
                "UPDATE cache SET hit_count = hit_count + 1, last_accessed = ? WHERE key = ?",
                (time.time(), key),
            )
            self._connection.commit()

        logger.info(
            "cache_hit",
            extra={"payload": {"key": key[:12], "file_path": str(path)}},
        )
        return result

    def set(self, path: Path, config: AnalyzerConfig, result: AnalysisResult) -> None:
        key = self._make_key(path, config)
        result_json = _result_to_json(result)
        st = path.stat()
        now = time.time()

        with self._lock:
            self._connection.execute(
                """INSERT OR REPLACE INTO cache
                   (key, result_json, created_at, hit_count, file_path, file_size, last_accessed)
                   VALUES (?, ?, ?, 1, ?, ?, ?)""",
                (key, result_json, now, str(path), st.st_size, now),
            )
            self._connection.commit()

        self._evict_if_needed()

        logger.info(
            "cache_set",
            extra={
                "payload": {
                    "key": key[:12],
                    "file_path": str(path),
                    "file_size": st.st_size,
                },
            },
        )

    def _invalidate_key(self, key: str) -> None:
        with self._lock:
            self._connection.execute("DELETE FROM cache WHERE key = ?", (key,))
            self._connection.commit()

    def invalidate(self, file_path: str | Path) -> int:
        path_str = str(Path(file_path).resolve())
        with self._lock:
            cursor = self._connection.execute(
                "DELETE FROM cache WHERE file_path = ?",
                (path_str,),
            )
            self._connection.commit()
            count = cursor.rowcount
        if count:
            logger.info(
                "cache_invalidate",
                extra={"payload": {"file_path": path_str, "removed": count}},
            )
        return count

    def clear(self) -> int:
        with self._lock:
            cursor = self._connection.execute("DELETE FROM cache")
            self._connection.commit()
            count = cursor.rowcount
        logger.info("cache_clear", extra={"payload": {"removed": count}})
        return count

    def stats(self) -> dict[str, Any]:
        with self._lock:
            total = self._connection.execute(
                "SELECT COUNT(*) FROM cache",
            ).fetchone()[0]
            total_hits = self._connection.execute(
                "SELECT COALESCE(SUM(hit_count), 0) FROM cache",
            ).fetchone()[0]
            total_size = self._connection.execute(
                "SELECT COALESCE(SUM(LENGTH(result_json)), 0) FROM cache",
            ).fetchone()[0]
            oldest = self._connection.execute(
                "SELECT COALESCE(MIN(created_at), 0) FROM cache",
            ).fetchone()[0]

        return {
            "total_entries": total,
            "total_hits": total_hits,
            "total_size_bytes": total_size,
            "max_entries": self._max_entries,
            "oldest_entry": oldest,
            "db_path": str(self._db_path),
        }

    def _evict_if_needed(self) -> None:
        with self._lock:
            count = self._connection.execute(
                "SELECT COUNT(*) FROM cache",
            ).fetchone()[0]
            if count <= self._max_entries:
                return

            to_delete = count - self._max_entries
            self._connection.execute(
                """DELETE FROM cache WHERE rowid IN (
                    SELECT rowid FROM cache
                    ORDER BY last_accessed ASC
                    LIMIT ?
                )""",
                (to_delete,),
            )
            self._connection.commit()
            logger.info(
                "cache_evict",
                extra={"payload": {"evicted": to_delete, "remaining": self._max_entries}},
            )

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def __del__(self) -> None:
        self.close()
