"""Tests for the Phase 1 embedded sqlite-vec + FTS5 local vector store."""

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytest.importorskip("sqlite_vec")

from services.knowledge import Knowledge
from services.sqlite_vector_store import (
    DB_FILENAME,
    SqliteVecClient,
    sanitize_fts_query,
    verify_readonly,
)


def test_extension_loading_is_disabled_after_init(tmp_path):
    client = SqliteVecClient(tmp_path)
    try:
        assert client._conn.execute("SELECT vec_version()").fetchone()[0]
        # Verify enable_load_extension(False) was restored after sqlite_vec.load().
        with pytest.raises(sqlite3.OperationalError):
            client._conn.load_extension("nonexistent_extension_probe")
    finally:
        client.close()


@pytest.mark.parametrize("dim", [2, 768])
def test_dynamic_dim_upsert_query_delete_and_reopen(tmp_path, dim):
    client = SqliteVecClient(tmp_path)
    col = client.get_or_create_collection("private_test")
    v1 = [1.0] + [0.0] * (dim - 1)
    v2 = [0.0, 1.0] + [0.0] * (dim - 2)
    col.add(
        ids=["doc1_0", "doc2_0"],
        documents=["AX-102 valve assembly", "garden irrigation guide"],
        embeddings=[v1, v2],
        metadatas=[
            {"doc_id": "doc1", "filename": "a.txt", "chunk": 0},
            {"doc_id": "doc2", "filename": "b.txt", "chunk": 0},
        ],
    )
    assert col.count() == 2

    # Idempotent upsert replaces content & vector without duplicating rows.
    col.add(
        ids=["doc1_0"],
        documents=["AX-102 updated valve"],
        embeddings=[v1],
        metadatas=[{"doc_id": "doc1", "filename": "a.txt", "chunk": 0}],
    )
    assert col.count() == 2

    res = col.query(query_embeddings=[v1], n_results=2)
    assert res["metadatas"][0][0]["doc_id"] == "doc1"
    assert res["documents"][0][0] == "AX-102 updated valve"
    assert res["distances"][0][0] == pytest.approx(0.0, abs=1e-5)
    assert res["distances"][0][1] == pytest.approx(1.0, abs=1e-5)

    # Read-only integrity check succeeds with sqlite-vec loaded.
    assert verify_readonly(tmp_path / DB_FILENAME) is True
    client.close()

    # Reopen from disk and confirm persistence + delete leaves no FTS or vec orphans.
    reopened = SqliteVecClient(tmp_path)
    try:
        rcol = reopened.get_or_create_collection("private_test")
        assert rcol.count() == 2
        found = rcol.get(where={"doc_id": "doc1"}, include=[])["ids"]
        assert found == ["doc1_0"]
        rcol.delete(found)
        assert rcol.count() == 1
        assert rcol.search_fts("AX-102") == []
        res_after = rcol.query(query_embeddings=[v1], n_results=5)
        assert [m["doc_id"] for m in res_after["metadatas"][0]] == ["doc2"]
    finally:
        reopened.close()


def test_validation_rejects_dim_mismatch_nonfinite_and_zero_vectors(tmp_path):
    client = SqliteVecClient(tmp_path)
    try:
        col = client.get_or_create_collection("private_val")
        with pytest.raises(ValueError, match="Zero-norm"):
            col.add(["z"], ["zero"], [[0.0, 0.0]], [{"doc_id": "d"}])
        with pytest.raises(ValueError, match="finite"):
            col.add(["n"], ["nan"], [[float("nan"), 1.0]], [{"doc_id": "d"}])
        with pytest.raises(ValueError, match="finite"):
            col.add(["i"], ["inf"], [[float("inf"), 1.0]], [{"doc_id": "d"}])
        assert col.count() == 0

        col.add(["ok"], ["valid"], [[1.0, 0.0]], [{"doc_id": "d1"}])
        with pytest.raises(ValueError, match="dimension mismatch"):
            col.add(["bad"], ["wrong"], [[1.0, 0.0, 0.0]], [{"doc_id": "d2"}])
        with pytest.raises(ValueError, match="dimension mismatch"):
            col.query(query_embeddings=[[1.0, 0.0, 0.0]], n_results=1)
        assert col.count() == 1
    finally:
        client.close()


def test_workspace_isolation_on_vec_and_fts(tmp_path):
    client = SqliteVecClient(tmp_path)
    try:
        ws_a = client.get_or_create_collection("shared_name", workspace_id="alpha")
        ws_b = client.get_or_create_collection("shared_name", workspace_id="beta")
        ws_a.add(["c1"], ["alpha secret AX-102"], [[1.0, 0.0]], [{"doc_id": "a1"}])
        ws_b.add(["c1"], ["beta public AX-102"], [[1.0, 0.0]], [{"doc_id": "b1"}])

        assert ws_a.count() == 1
        assert ws_b.count() == 1
        assert [m["doc_id"] for m in ws_a.query([[1.0, 0.0]], 5)["metadatas"][0]] == ["a1"]
        assert [m["doc_id"] for m in ws_b.query([[1.0, 0.0]], 5)["metadatas"][0]] == ["b1"]
        assert [r["doc_id"] for r in ws_a.search_fts("AX-102")] == ["a1"]
        assert [r["doc_id"] for r in ws_b.search_fts("AX-102")] == ["b1"]
    finally:
        client.close()


def test_fts_sanitizer_handles_operators_and_punctuation(tmp_path):
    assert sanitize_fts_query("  ") == ""
    client = SqliteVecClient(tmp_path)
    try:
        col = client.get_or_create_collection("private_fts")
        col.add(
            ["c1"],
            ["Model v1.5 passed AX-102 test"],
            [[1.0, 0.0]],
            [{"doc_id": "d1"}],
        )
        for tricky in ['AX-102', 'v1.5', '"unclosed', 'NOT OR * AND', '(((v1.5)))']:
            hits = col.search_fts(tricky)
            if "AX-102" in tricky or "v1.5" in tricky:
                assert len(hits) == 1
        assert col.search_fts("   ") == []
    finally:
        client.close()


@pytest.mark.parametrize("count,k,expected", [(3, 2, 3), (25, 2, 20), (30, 6, 24)])
def test_knowledge_sqlite_vec_backend_parity(tmp_path, monkeypatch, count, k, expected):
    monkeypatch.setenv("VECTOR_STORE_BACKEND", "sqlite_vec")
    store = Knowledge(str(tmp_path), "fixture", "http://localhost")
    try:
        assert store.backend == "sqlite_vec"
        monkeypatch.setattr(store, "embed", lambda texts: [[1.0, 0.0] for _ in texts])
        store.collection.add(
            ids=[str(i) for i in range(count)],
            embeddings=[[1.0, i / 100] for i in range(count)],
            documents=[f"garden AX-{i}" for i in range(count)],
            metadatas=[{"doc_id": f"d{i}", "filename": "f.txt", "chunk": i} for i in range(count)],
        )
        orig_query = store.collection.query

        def observed_query(**kwargs):
            assert kwargs["n_results"] == expected
            return orig_query(**kwargs)

        monkeypatch.setattr(store.collection, "query", observed_query)
        matches = store.search(f"garden AX-{expected - 1}", k)
        assert len(matches) == k
        assert matches[0]["chunk"] == expected - 1
    finally:
        store.client.close()


def test_knowledge_rejects_unknown_and_removed_chroma_backend(tmp_path):
    with pytest.raises(ValueError, match="Unsupported VECTOR_STORE_BACKEND"):
        Knowledge(str(tmp_path), "fixture", "http://localhost", backend="unknown")
    with pytest.raises(ValueError, match="removed in Phase 3"):
        Knowledge(str(tmp_path), "fixture", "http://localhost", backend="chroma")
    reqs = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text(encoding="utf-8")
    assert "chromadb" not in reqs.lower()
    assert "orjson" not in reqs.lower()
    import sys
    assert "chromadb" not in sys.modules
    assert "orjson" not in sys.modules


def test_knowledge_defaults_to_sqlite_vec(tmp_path, monkeypatch):
    monkeypatch.delenv("VECTOR_STORE_BACKEND", raising=False)
    store = Knowledge(str(tmp_path), "fixture", "http://localhost")
    try:
        assert store.backend == "sqlite_vec"
    finally:
        store.client.close()
