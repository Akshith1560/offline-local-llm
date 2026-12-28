"""Embedded sqlite-vec + FTS5 local vector store (zero chromadb / orjson).

Phase 1 of the chromadb exit migration: implements the minimal collection
interface used by ``services.knowledge.Knowledge`` behind
``VECTOR_STORE_BACKEND=sqlite_vec`` while keeping ``chroma`` as the Phase 1
default for zero-risk rollback.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
import struct
import tempfile
import threading
import warnings
from contextlib import closing
from pathlib import Path
from typing import Any

DB_FILENAME = "vectors.sqlite3"
MAX_KNN_RESULTS = 4096
MAX_EMBEDDING_DIM = 16000
_SAFE_WORKSPACE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")
_FTS_TOKEN_RE = re.compile(r"[^\W_]+(?:[-.][^\W_]+)*")


def _check_sqlite_wal_safety() -> None:
    """Warn if the linked SQLite build predates WAL-reset fix releases."""
    ver = sqlite3.sqlite_version_info
    patched = (
        ver >= (3, 51, 3)
        or (ver[:2] == (3, 50) and ver[2] >= 7)
        or (ver[:2] == (3, 44) and ver[2] >= 6)
    )
    if not patched:
        warnings.warn(
            f"SQLite {sqlite3.sqlite_version} may be affected by historical WAL-reset bugs; "
            "stop writers or checkpoint before copying vectors.sqlite3 backups.",
            RuntimeWarning,
            stacklevel=2,
        )


def _load_sqlite_vec(conn: sqlite3.Connection) -> None:
    """Load sqlite-vec safely and always disable extension loading afterwards."""
    import sqlite_vec

    if not hasattr(conn, "enable_load_extension"):
        raise RuntimeError(
            "Python sqlite3 build does not support loadable extensions (required by sqlite-vec)."
        )
    conn.enable_load_extension(True)
    try:
        sqlite_vec.load(conn)
    finally:
        conn.enable_load_extension(False)


def _open_connection(db_path: Path, *, readonly: bool = False) -> sqlite3.Connection:
    if readonly:
        uri = f"{db_path.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    else:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), check_same_thread=False, isolation_level=None)
    try:
        _load_sqlite_vec(conn)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA foreign_keys = ON")
        if not readonly:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
    except Exception:
        conn.close()
        raise
    return conn


def verify_readonly(db_path: str | Path) -> bool:
    """Deep read-only verification for sqlite-vec + FTS5 + FK + vec0 rowid parity.

    Note: ``PRAGMA integrity_check`` alone returns ``ok`` even when ``vec0``
    shadow rows are missing or corrupted. Always load sqlite-vec and cross-check
    ``chunks``, ``chunks_fts``, and every ``vec_chunks_*`` virtual table.
    """
    verify_deep(db_path)
    return True


def verify_deep(db_path: str | Path) -> dict[str, Any]:
    """Validate SQLite, FKs, FTS5, and vec0 rowids/byte-lengths read-only."""
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"Vector database not found: {path}")
    conn = _open_connection(path, readonly=True)
    try:
        integrity = [tuple(r) for r in conn.execute("PRAGMA integrity_check").fetchall()]
        if integrity != [("ok",)]:
            raise sqlite3.DatabaseError(f"SQLite integrity check failed: {integrity!r}")
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise sqlite3.DatabaseError(f"Foreign key check failed: {fk_errors!r}")
        chunk_count = int(conn.execute("SELECT COUNT(*) AS n FROM chunks").fetchone()["n"])
        fts_count = int(conn.execute("SELECT COUNT(*) AS n FROM chunks_fts_docsize").fetchone()["n"])
        if chunk_count != fts_count:
            raise sqlite3.DatabaseError(
                f"FTS5 docsize mismatch: chunks={chunk_count}, chunks_fts_docsize={fts_count}"
            )
        # Touch the FTS5 index read-only (INSERT 'integrity-check' requires write mode).
        conn.execute("SELECT rowid FROM chunks_fts LIMIT 1").fetchall()
        meta_rows = conn.execute(
            "SELECT collection_key, embedding_dim FROM store_meta ORDER BY collection_key"
        ).fetchall()
        collections: dict[str, int] = {}
        for row in meta_rows:
            collection_key = str(row["collection_key"])
            dim = None if row["embedding_dim"] is None else int(row["embedding_dim"])
            chunk_rids = {
                int(r["rid"])
                for r in conn.execute(
                    "SELECT rid FROM chunks WHERE collection_key = ?",
                    (collection_key,),
                ).fetchall()
            }
            if dim is None:
                if chunk_rids:
                    raise sqlite3.DatabaseError(
                        f"Collection {collection_key!r} has {len(chunk_rids)} chunks with null embedding_dim"
                    )
                collections[collection_key] = 0
                continue
            vec_table = _vec_table_name(collection_key)
            table_exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (vec_table,),
            ).fetchone()
            if table_exists is None:
                raise sqlite3.DatabaseError(f"Missing vec0 table {vec_table!r} for {collection_key!r}")
            vec_rows = conn.execute(
                f"SELECT rowid, length(embedding) AS blob_len FROM {vec_table}"
            ).fetchall()
            vec_rids = {int(r["rowid"]) for r in vec_rows}
            if chunk_rids != vec_rids:
                raise sqlite3.DatabaseError(
                    f"vec0 rowid mismatch for {collection_key!r}: "
                    f"chunks={len(chunk_rids)}, vec0={len(vec_rids)}"
                )
            expected_bytes = dim * 4
            bad_lengths = [int(r["blob_len"]) for r in vec_rows if int(r["blob_len"]) != expected_bytes]
            if bad_lengths:
                raise sqlite3.DatabaseError(
                    f"Invalid vector byte length in {vec_table!r}: expected {expected_bytes}, "
                    f"saw {bad_lengths[:3]}"
                )
            collections[collection_key] = len(chunk_rids)
        return {"ok": True, "collections": collections}
    finally:
        conn.close()


def backup_sqlite_vec(source_db: str | Path, dest_db: str | Path) -> dict[str, Any]:
    """Create a consistent backup using SQLite Online Backup API and verify it."""
    src_path = Path(source_db)
    dst_path = Path(dest_db)
    if not src_path.is_file():
        raise FileNotFoundError(f"Source vector database not found: {src_path}")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".vectors_backup_", suffix=".sqlite3", dir=dst_path.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with (
            closing(sqlite3.connect(str(src_path), timeout=10.0)) as src_conn,
            closing(sqlite3.connect(str(tmp_path))) as dst_conn,
        ):
            src_conn.backup(dst_conn, pages=-1)
        report = verify_deep(tmp_path)
        os.replace(tmp_path, dst_path)
        return report
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def sanitize_fts_query(text: str) -> str:
    """Quote extracted terms so FTS5 operators/punctuation never raise syntax errors."""
    tokens = _FTS_TOKEN_RE.findall((text or "").casefold())
    if not tokens:
        return ""
    seen: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.append(tok)
    return " OR ".join('"' + tok.replace('"', '""') + '"' for tok in seen[:32])


def _validate_vector(vector: list[float] | tuple[float, ...], expected_dim: int | None) -> list[float]:
    if not isinstance(vector, (list, tuple)) or len(vector) == 0:
        raise ValueError("Embedding vector must be a non-empty sequence of floats")
    dim = len(vector)
    if dim > MAX_EMBEDDING_DIM:
        raise ValueError(f"Embedding dimension {dim} exceeds limit {MAX_EMBEDDING_DIM}")
    if expected_dim is not None and dim != expected_dim:
        raise ValueError(f"Embedding dimension mismatch: expected {expected_dim}, got {dim}")
    cleaned: list[float] = []
    norm_sq = 0.0
    for val in vector:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise TypeError("Embedding values must be finite numbers")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError("Embedding values must be finite (NaN/Inf rejected)")
        cleaned.append(fval)
        norm_sq += fval * fval
    if norm_sq == 0.0:
        raise ValueError("Zero-norm embedding rejected for cosine distance")
    return cleaned


def _pack_f32(values: list[float]) -> bytes:
    return struct.pack(f"<{len(values)}f", *values)


def _vec_table_name(collection_key: str) -> str:
    # Derive identifier strictly from SHA-256 hex so arbitrary names never enter DDL.
    digest = hashlib.sha256(collection_key.encode("utf-8")).hexdigest()[:16]
    return f"vec_chunks_{digest}"


_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS store_meta (
    collection_key   TEXT PRIMARY KEY,
    workspace_id     TEXT NOT NULL DEFAULT 'default',
    name             TEXT NOT NULL,
    embedding_dim    INTEGER CHECK (embedding_dim IS NULL OR (embedding_dim BETWEEN 1 AND 16000)),
    distance_metric  TEXT NOT NULL DEFAULT 'cosine' CHECK (distance_metric IN ('cosine')),
    schema_version   INTEGER NOT NULL DEFAULT 1,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS chunks (
    rid              INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_id         TEXT NOT NULL,
    collection_key   TEXT NOT NULL REFERENCES store_meta(collection_key) ON DELETE CASCADE,
    workspace_id     TEXT NOT NULL DEFAULT 'default',
    doc_id           TEXT NOT NULL DEFAULT '',
    content          TEXT NOT NULL,
    metadata_json    TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(metadata_json)),
    UNIQUE (collection_key, chunk_id)
);

CREATE INDEX IF NOT EXISTS idx_chunks_scope_doc
    ON chunks (collection_key, workspace_id, doc_id);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    content,
    content='chunks',
    content_rowid='rid',
    tokenize="unicode61 tokenchars '-.'"
);

CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, content) VALUES (new.rid, new.content);
END;

CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, content)
    VALUES ('delete', old.rid, old.content);
END;

CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, content)
    VALUES ('delete', old.rid, old.content);
    INSERT INTO chunks_fts(rowid, content) VALUES (new.rid, new.content);
END;
"""


class SqliteVecCollection:
    """Drop-in collection matching the subset of ChromaDB API used by Knowledge."""

    def __init__(self, client: SqliteVecClient, name: str, workspace_id: str = "default"):
        if not _SAFE_NAME_RE.match(name):
            raise ValueError(f"Invalid collection name: {name!r}")
        if not _SAFE_WORKSPACE_RE.match(workspace_id):
            raise ValueError(f"Invalid workspace_id: {workspace_id!r}")
        self._client = client
        self.name = name
        self.workspace_id = workspace_id
        self.collection_key = f"{workspace_id}:{name}"
        self._vec_table = _vec_table_name(self.collection_key)
        with self._client._lock:
            self._client._conn.execute(
                "INSERT OR IGNORE INTO store_meta (collection_key, workspace_id, name, distance_metric) "
                "VALUES (?, ?, ?, 'cosine')",
                (self.collection_key, self.workspace_id, self.name),
            )

    def _get_dim(self) -> int | None:
        row = self._client._conn.execute(
            "SELECT embedding_dim FROM store_meta WHERE collection_key = ?",
            (self.collection_key,),
        ).fetchone()
        return None if row is None or row["embedding_dim"] is None else int(row["embedding_dim"])

    def _ensure_vec_table(self, dim: int) -> None:
        # vec0 requires fixed dimension at CREATE time; persist dim in store_meta
        # and reject mismatches on all subsequent inserts and queries.
        current = self._get_dim()
        if current is None:
            self._client._conn.execute(
                f"CREATE VIRTUAL TABLE IF NOT EXISTS {self._vec_table} USING vec0("
                f"workspace_id TEXT PARTITION KEY, "
                f"embedding FLOAT[{dim}] distance_metric=cosine"
                f")"
            )
            self._client._conn.execute(
                "UPDATE store_meta SET embedding_dim = ? WHERE collection_key = ?",
                (dim, self.collection_key),
            )
        elif current != dim:
            raise ValueError(f"Embedding dimension mismatch: expected {current}, got {dim}")

    def add(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        if not ids:
            return
        if not (len(ids) == len(documents) == len(embeddings)):
            raise ValueError("ids, documents, and embeddings must have equal length")
        if metadatas is None:
            metadatas = [{} for _ in ids]
        elif len(metadatas) != len(ids):
            raise ValueError("metadatas must match ids length")

        # Validate batch BEFORE acquiring the write lock or starting a transaction.
        batch_dim: int | None = None
        packed_vectors: list[bytes] = []
        serialized_meta: list[str] = []
        doc_ids: list[str] = []
        for vec, meta in zip(embeddings, metadatas):
            clean = _validate_vector(vec, batch_dim)
            batch_dim = len(clean)
            packed_vectors.append(_pack_f32(clean))
            meta_obj = dict(meta or {})
            serialized_meta.append(json.dumps(meta_obj, ensure_ascii=False, separators=(",", ":")))
            doc_ids.append(str(meta_obj.get("doc_id", "")))
        assert batch_dim is not None

        conn = self._client._conn
        with self._client._lock:
            conn.execute("BEGIN IMMEDIATE")
            try:
                self._ensure_vec_table(batch_dim)
                for chunk_id, doc_id, content, meta_json, blob in zip(
                    ids, doc_ids, documents, serialized_meta, packed_vectors
                ):
                    existing = conn.execute(
                        "SELECT rid FROM chunks WHERE collection_key = ? AND chunk_id = ?",
                        (self.collection_key, chunk_id),
                    ).fetchone()
                    if existing is not None:
                        old_rid = int(existing["rid"])
                        conn.execute(f"DELETE FROM {self._vec_table} WHERE rowid = ?", (old_rid,))
                        conn.execute("DELETE FROM chunks WHERE rid = ?", (old_rid,))
                    cur = conn.execute(
                        "INSERT INTO chunks (chunk_id, collection_key, workspace_id, doc_id, content, metadata_json) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (chunk_id, self.collection_key, self.workspace_id, doc_id, content, meta_json),
                    )
                    rid = int(cur.lastrowid)
                    conn.execute(
                        f"INSERT INTO {self._vec_table} (rowid, workspace_id, embedding) VALUES (?, ?, ?)",
                        (rid, self.workspace_id, blob),
                    )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def count(self) -> int:
        with self._client._lock:
            row = self._client._conn.execute(
                "SELECT COUNT(*) AS n FROM chunks WHERE collection_key = ? AND workspace_id = ?",
                (self.collection_key, self.workspace_id),
            ).fetchone()
            return int(row["n"]) if row else 0

    def get(
        self,
        where: dict[str, Any] | None = None,
        include: list[str] | None = None,
    ) -> dict[str, list[Any]]:
        include_set = set(include or [])
        clauses = ["collection_key = ?", "workspace_id = ?"]
        params: list[Any] = [self.collection_key, self.workspace_id]
        if where:
            for key, value in where.items():
                if not re.fullmatch(r"[A-Za-z0-9_]+", str(key)):
                    raise ValueError(f"Unsupported metadata filter key: {key!r}")
                if key == "doc_id":
                    clauses.append("doc_id = ?")
                    params.append(str(value))
                else:
                    clauses.append("json_extract(metadata_json, ?) = ?")
                    params.append(f"$.{key}")
                    params.append(value)
        sql = f"SELECT chunk_id, content, metadata_json FROM chunks WHERE {' AND '.join(clauses)} ORDER BY rid"
        with self._client._lock:
            rows = self._client._conn.execute(sql, params).fetchall()
        out: dict[str, list[Any]] = {"ids": [r["chunk_id"] for r in rows]}
        if "metadatas" in include_set:
            out["metadatas"] = [json.loads(r["metadata_json"]) for r in rows]
        if "documents" in include_set:
            out["documents"] = [r["content"] for r in rows]
        return out

    def delete(self, ids: list[str]) -> None:
        if not ids:
            return
        conn = self._client._conn
        dim = self._get_dim()
        placeholders = ",".join("?" for _ in ids)
        with self._client._lock:
            conn.execute("BEGIN IMMEDIATE")
            try:
                rows = conn.execute(
                    f"SELECT rid FROM chunks WHERE collection_key = ? AND workspace_id = ? "
                    f"AND chunk_id IN ({placeholders})",
                    [self.collection_key, self.workspace_id, *ids],
                ).fetchall()
                rids = [int(r["rid"]) for r in rows]
                if rids:
                    rid_ph = ",".join("?" for _ in rids)
                    if dim is not None:
                        conn.execute(f"DELETE FROM {self._vec_table} WHERE rowid IN ({rid_ph})", rids)
                    conn.execute(f"DELETE FROM chunks WHERE rid IN ({rid_ph})", rids)
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def query(
        self,
        query_embeddings: list[list[float]],
        n_results: int = 10,
        include: list[str] | None = None,
    ) -> dict[str, list[list[Any]]]:
        if n_results < 1 or n_results > MAX_KNN_RESULTS:
            raise ValueError(f"n_results must be between 1 and {MAX_KNN_RESULTS}")
        include_set = set(include or ["documents", "metadatas", "distances"])
        conn = self._client._conn

        all_docs: list[list[str]] = []
        all_metas: list[list[dict[str, Any]]] = []
        all_dists: list[list[float]] = []

        with self._client._lock:
            dim = self._get_dim()
            total = self.count()
            if dim is None or total == 0:
                empty: dict[str, list[list[Any]]] = {}
                if "documents" in include_set:
                    empty["documents"] = [[] for _ in query_embeddings]
                if "metadatas" in include_set:
                    empty["metadatas"] = [[] for _ in query_embeddings]
                if "distances" in include_set:
                    empty["distances"] = [[] for _ in query_embeddings]
                return empty

            k = min(n_results, total)
            for raw_vec in query_embeddings:
                blob = _pack_f32(_validate_vector(raw_vec, dim))
                rows = conn.execute(
                    f"SELECT v.distance, c.content, c.metadata_json "
                    f"FROM {self._vec_table} v "
                    f"JOIN chunks c ON c.rid = v.rowid "
                    f"WHERE v.embedding MATCH ? AND v.workspace_id = ? AND k = ? "
                    f"AND c.collection_key = ? "
                    f"ORDER BY v.distance ASC",
                    (blob, self.workspace_id, k, self.collection_key),
                ).fetchall()
                all_docs.append([r["content"] for r in rows])
                all_metas.append([json.loads(r["metadata_json"]) for r in rows])
                all_dists.append([float(r["distance"]) for r in rows])

        result: dict[str, list[list[Any]]] = {}
        if "documents" in include_set:
            result["documents"] = all_docs
        if "metadatas" in include_set:
            result["metadatas"] = all_metas
        if "distances" in include_set:
            result["distances"] = all_dists
        return result

    def search_fts(self, query_text: str, limit: int = 20) -> list[dict[str, Any]]:
        """Sanitized FTS5 BM25 helper scoped to this collection and workspace."""
        fts_query = sanitize_fts_query(query_text)
        if not fts_query or limit < 1:
            return []
        with self._client._lock:
            rows = self._client._conn.execute(
                "SELECT c.chunk_id, c.content, c.metadata_json, bm25(chunks_fts) AS rank "
                "FROM chunks_fts "
                "JOIN chunks c ON c.rid = chunks_fts.rowid "
                "WHERE chunks_fts MATCH ? AND c.collection_key = ? AND c.workspace_id = ? "
                "ORDER BY rank ASC LIMIT ?",
                (fts_query, self.collection_key, self.workspace_id, limit),
            ).fetchall()
        return [
            {
                **json.loads(r["metadata_json"]),
                "id": r["chunk_id"],
                "text": r["content"],
                "bm25": float(r["rank"]),
            }
            for r in rows
        ]


class SqliteVecClient:
    """Thread-safe embedded SQLite client for sqlite-vec + FTS5 storage."""

    def __init__(self, path: str | Path, filename: str = DB_FILENAME):
        _check_sqlite_wal_safety()
        self.db_path = Path(path) / filename
        self._lock = threading.RLock()
        self._conn = _open_connection(self.db_path, readonly=False)
        with self._lock:
            self._conn.executescript(_SCHEMA_SQL)

    def get_or_create_collection(
        self,
        name: str,
        workspace_id: str = "default",
        **_ignored: Any,
    ) -> SqliteVecCollection:
        return SqliteVecCollection(self, name=name, workspace_id=workspace_id)

    def close(self) -> None:
        with self._lock:
            self._conn.close()
