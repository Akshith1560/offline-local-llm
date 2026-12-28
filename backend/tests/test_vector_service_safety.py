import logging
import sys
import types

import pytest

from backend.services import vector_service
from backend.services.vector_service import VectorService, _validated_embedding_dims


def _make_stub_service() -> VectorService:
    svc = object.__new__(VectorService)
    svc.is_cloud = False
    svc.collection = None
    svc.embed_client = None
    svc.client = None
    svc.db_path = "./chroma_data"
    return svc


@pytest.mark.parametrize("dims", [0, -1, 16001])
def test_validated_embedding_dims_rejects_out_of_range(monkeypatch, dims):
    monkeypatch.setattr(vector_service.settings, "EMBEDDING_DIMENSIONS", dims, raising=False)
    with pytest.raises(ValueError, match="EMBEDDING_DIMENSIONS"):
        _validated_embedding_dims()


def test_validated_embedding_dims_accepts_valid_value(monkeypatch):
    monkeypatch.setattr(vector_service.settings, "EMBEDDING_DIMENSIONS", 768, raising=False)
    assert _validated_embedding_dims() == 768


def test_add_documents_rejects_mismatched_ids_and_metadatas():
    svc = _make_stub_service()
    with pytest.raises(ValueError, match="ids length"):
        svc.add_documents(["hello", "world"], ids=["only-one"])
    with pytest.raises(ValueError, match="metadatas length"):
        svc.add_documents(["hello", "world"], metadatas=[{"a": 1}])


def test_query_returns_empty_for_non_positive_n_results():
    svc = _make_stub_service()
    assert svc.query("hello", n_results=0) == []
    assert svc.query("hello", n_results=-3) == []


def test_local_mode_refuses_removed_chromadb_backend():
    with pytest.raises(RuntimeError, match="sqlite-vec"):
        VectorService()
    svc = _make_stub_service()
    with pytest.raises(RuntimeError, match="removed in Phase 3"):
        svc.add_documents(["hello"])
    with pytest.raises(RuntimeError, match="removed in Phase 3"):
        svc.query("hello")


def test_neon_connection_errors_redact_credentials(monkeypatch, caplog):
    secret_url = (
        "postgresql://neon_user:s3cr3t-pass@ep-example.neon.tech/db?sslmode=require"
    )
    monkeypatch.setattr(
        vector_service.settings, "NEON_DATABASE_URL", secret_url, raising=False
    )

    def fake_connect(*args, **kwargs):
        raise ConnectionError(
            f"could not connect to {secret_url}: "
            "password=s3cr3t-pass token=tok-123"
        )

    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.connect = fake_connect
    fake_pgvector = types.ModuleType("pgvector")
    fake_pgvector_psycopg = types.ModuleType("pgvector.psycopg")
    fake_pgvector_psycopg.register_vector = lambda conn: None
    fake_pgvector.psycopg = fake_pgvector_psycopg
    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    monkeypatch.setitem(sys.modules, "pgvector", fake_pgvector)
    monkeypatch.setitem(sys.modules, "pgvector.psycopg", fake_pgvector_psycopg)

    svc = _make_stub_service()
    svc.is_cloud = True
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ConnectionError) as excinfo:
            svc._get_neon_conn(register_vec=False)

    rendered = str(excinfo.value)
    for leaked in ("neon_user", "s3cr3t-pass", "tok-123"):
        assert leaked not in rendered
        assert leaked not in caplog.text
    assert "REDACTED" in rendered
    assert "REDACTED" in caplog.text


def test_local_mode_blocks_neon_connections_and_cloud_embeddings(monkeypatch):
    svc = _make_stub_service()
    svc.is_cloud = False

    with pytest.raises(RuntimeError, match="disabled.*DEPLOYMENT_MODE=local"):
        svc._get_neon_conn()
    with pytest.raises(RuntimeError, match="disabled.*DEPLOYMENT_MODE=local"):
        svc._embed(["synthetic fixture"])


def test_neon_registration_failure_closes_open_connection(monkeypatch):
    connection = types.SimpleNamespace(closed=False)
    connection.close = lambda: setattr(connection, "closed", True)
    monkeypatch.setattr(vector_service.settings, "NEON_DATABASE_URL", "postgresql://fixture")

    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.connect = lambda *args, **kwargs: connection
    fake_pgvector = types.ModuleType("pgvector")
    fake_pgvector_psycopg = types.ModuleType("pgvector.psycopg")

    def fail_registration(conn):
        raise RuntimeError("synthetic registration failure")

    fake_pgvector_psycopg.register_vector = fail_registration
    fake_pgvector.psycopg = fake_pgvector_psycopg
    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    monkeypatch.setitem(sys.modules, "pgvector", fake_pgvector)
    monkeypatch.setitem(sys.modules, "pgvector.psycopg", fake_pgvector_psycopg)

    svc = _make_stub_service()
    svc.is_cloud = True
    with pytest.raises(RuntimeError, match="synthetic registration failure"):
        svc._get_neon_conn()

    assert connection.closed is True


def test_neon_initialization_uses_pgvector_schema_and_closes_resources(
    monkeypatch,
):
    calls = {"sql": [], "commits": 0}

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, params=None):
            calls["sql"].append(query)

    class FakeConnection:
        closed = False

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.closed = True
            return False

        def cursor(self):
            return FakeCursor()

        def commit(self):
            calls["commits"] += 1

    connection = FakeConnection()
    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.connect = lambda *args, **kwargs: connection
    fake_pgvector = types.ModuleType("pgvector")
    fake_pgvector_psycopg = types.ModuleType("pgvector.psycopg")
    fake_pgvector_psycopg.register_vector = lambda conn: None
    fake_pgvector.psycopg = fake_pgvector_psycopg
    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    monkeypatch.setitem(sys.modules, "pgvector", fake_pgvector)
    monkeypatch.setitem(sys.modules, "pgvector.psycopg", fake_pgvector_psycopg)

    class FakeEmbeddingClient:
        closed = False

        def close(self):
            self.closed = True

    embedding_client = FakeEmbeddingClient()
    fake_openai = types.ModuleType("openai")
    fake_openai.OpenAI = lambda **kwargs: embedding_client
    monkeypatch.setitem(sys.modules, "openai", fake_openai)
    monkeypatch.setattr(vector_service.settings, "CLOUD_API_KEY", "synthetic-key")
    monkeypatch.setattr(vector_service.settings, "NEON_DATABASE_URL", "postgresql://fixture")
    monkeypatch.setattr(vector_service.settings, "EMBEDDING_DIMENSIONS", 3)

    svc = _make_stub_service()
    svc.is_cloud = True
    svc._initialize_neon()

    assert connection.closed is True
    assert calls["commits"] == 1
    assert any("CREATE EXTENSION IF NOT EXISTS vector" in sql for sql in calls["sql"])
    assert any("embedding VECTOR(3)" in sql for sql in calls["sql"])
    assert svc.embed_client is embedding_client
    svc.close()
    assert embedding_client.closed is True
    assert svc.embed_client is None
