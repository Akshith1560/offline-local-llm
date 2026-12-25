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
