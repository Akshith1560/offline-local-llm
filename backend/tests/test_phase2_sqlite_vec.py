"""Phase 2 tests for deep vec0 verification, online backup, archive, and migration."""

from __future__ import annotations

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from scripts import free_cloud_archive as archive
from scripts import migrate_chroma_to_sqlite_vec as migrator
from services.sqlite_vector_store import (
    DB_FILENAME,
    SqliteVecClient,
    _vec_table_name,
    backup_sqlite_vec,
    verify_deep,
)


class _FakeChromaCollection:
    def __init__(self, name: str, records: list[tuple[str, str, dict[str, Any], list[float]]]):
        self.name = name
        self._records = records

    def get(self, offset: int = 0, limit: int = 100, include: list[str] | None = None):
        batch = self._records[offset : offset + limit]
        return {
            "ids": [r[0] for r in batch],
            "documents": [r[1] for r in batch],
            "metadatas": [r[2] for r in batch],
            "embeddings": [r[3] for r in batch],
        }

    def query(self, query_embeddings: list[list[float]], n_results: int = 5, include: list[str] | None = None):
        q = query_embeddings[0]
        ranked = sorted(
            ((migrator._cosine_distance(q, r[3]), r[0]) for r in self._records),
            key=lambda p: (p[0], p[1]),
        )[:n_results]
        return {"ids": [[cid for _, cid in ranked]]}


class _FakeChromaClient:
    def __init__(self, collections: dict[str, list[tuple[str, str, dict[str, Any], list[float]]]]):
        self._collections = {k: _FakeChromaCollection(k, v) for k, v in collections.items()}

    def list_collections(self):
        return list(self._collections.keys())

    def get_collection(self, name: str):
        return self._collections[name]


def _seed_store(folder: Path) -> Path:
    client = SqliteVecClient(path=folder)
    try:
        col = client.get_or_create_collection("docs")
        col.add(
            ids=["c1", "c2", "c3"],
            documents=["alpha guide", "beta notes", "gamma specs"],
            metadatas=[{"doc_id": "d1"}, {"doc_id": "d2"}, {"doc_id": "d3"}],
            embeddings=[[1.0, 0.0, 0.0], [0.8, 0.6, 0.0], [0.0, 1.0, 0.0]],
        )
        return client.db_path
    finally:
        client.close()


def test_verify_deep_catches_missing_vec0_row_despite_pragma_ok(tmp_path):
    db_path = _seed_store(tmp_path)
    assert verify_deep(db_path) == {"ok": True, "collections": {"default:docs": 3}}

    vec_table = _vec_table_name("default:docs")
    with closing(sqlite3.connect(str(db_path))) as conn:
        import sqlite_vec

        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.execute(f"DELETE FROM {vec_table} WHERE rowid = 1")
        conn.commit()
        # Demonstrates why PRAGMA integrity_check alone is insufficient for vec0.
        assert conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]

    with pytest.raises(sqlite3.DatabaseError, match="vec0 rowid mismatch"):
        verify_deep(db_path)


def test_online_backup_and_archive_roundtrip_sqlite_vec(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ROOT", tmp_path)
    snap = tmp_path / ".free-cloud/backups/vec-one"
    snap.mkdir(parents=True)
    db_path = _seed_store(snap)

    backup_db = tmp_path / "copied" / DB_FILENAME
    report = backup_sqlite_vec(db_path, backup_db)
    assert report == {"ok": True, "collections": {"default:docs": 3}}

    zip_out = tmp_path / "exports" / "vec.zip"
    archive.export(snap, zip_out)
    restored = tmp_path / "restored"
    archive.restore(zip_out, restored)
    assert verify_deep(restored / DB_FILENAME) == {"ok": True, "collections": {"default:docs": 3}}


def test_archive_verify_rejects_missing_vec0_row(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "ROOT", tmp_path)
    snap = tmp_path / ".free-cloud/backups/vec-bad"
    snap.mkdir(parents=True)
    db_path = _seed_store(snap)
    vec_table = _vec_table_name("default:docs")
    with closing(sqlite3.connect(str(db_path))) as conn:
        import sqlite_vec

        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.execute(f"DELETE FROM {vec_table} WHERE rowid = 1")
        conn.commit()
    with pytest.raises(ValueError, match="vec0 rowid mismatch"):
        archive.export(snap, tmp_path / "exports" / "bad.zip")


def test_migrate_paginated_parity_and_atomic_swap(tmp_path):
    records = [
        ("id_1", "zero setup rag", {"doc_id": "d1", "chunk": 0}, [1.0, 0.0, 0.0, 0.0]),
        ("id_2", "sqlite vec search", {"doc_id": "d1", "chunk": 1}, [0.9, 0.4358899, 0.0, 0.0]),
        ("id_3", "fts5 lexical boost", {"doc_id": "d2", "chunk": 0}, [0.0, 1.0, 0.0, 0.0]),
        ("id_4", "backup online api", {"doc_id": "d2", "chunk": 1}, [0.0, 0.0, 1.0, 0.0]),
        ("id_5", "offline embedding", {"doc_id": "d3", "chunk": 0}, [0.5, 0.5, 0.5, 0.5]),
    ]
    fake_client = _FakeChromaClient({"private_abc123": records})
    dest = tmp_path / "migrated"
    report = migrator.migrate_from_client(
        fake_client,
        dest,
        batch_size=2,
        sample_queries=5,
        top_k=3,
    )
    info = report["collections"]["private_abc123"]
    assert info["count"] == 5
    assert info["max_cosine_diff"] < 1e-5
    assert info["avg_recall_at_k"] == 1.0
    assert (dest / DB_FILENAME).is_file()
    assert verify_deep(dest / DB_FILENAME) == {"ok": True, "collections": {"default:private_abc123": 5}}

    with pytest.raises(FileExistsError):
        migrator.migrate_from_client(fake_client, dest, batch_size=2)

    stale_wal = dest / f"{DB_FILENAME}-wal"
    stale_wal.write_bytes(b"stale-wal")
    report2 = migrator.migrate_from_client(fake_client, dest, batch_size=2, overwrite=True)
    assert "previous_files" in report2 and len(report2["previous_files"]) == 3
    assert any(p.endswith(f"{DB_FILENAME}.bak-" + p.rsplit(".bak-", 1)[1]) for p in report2["previous_files"])
    assert not stale_wal.exists()
    assert not (dest / f"{DB_FILENAME}-shm").exists()
