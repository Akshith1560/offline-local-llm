import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.knowledge import Knowledge, rerank, search_terms


def test_terms():
    assert search_terms("AX-102, ax-102 / v1.5 東京") == {"ax-102", "v1.5", "東京"}


def test_ranking():
    first = {"text": "garden AX-101", "distance": 0.1}
    second = {"text": "garden AX-102", "distance": 0.3}
    assert rerank([first, second], "garden AX-102", 1) == [second]
    other = {"text": "garden gate", "distance": 0.1}
    assert rerank([first, other], "gate", 2) == [other, first]
    assert rerank([first, other], "garden", 2) == [first, other]
    assert rerank([first, other], "  ", 1) == [first]


@pytest.mark.parametrize("count,k,expected", [(3, 2, 3), (25, 2, 20), (30, 6, 24)])
def test_candidate_window(tmp_path, monkeypatch, count, k, expected):
    store = Knowledge(str(tmp_path), "fixture", "http://localhost")
    monkeypatch.setattr(store, "embed", lambda texts: [[1., 0.] for text in texts])
    store.collection.add(
        ids=[str(i) for i in range(count)],
        embeddings=[[1., i / 100] for i in range(count)],
        documents=[f"garden AX-{i}" for i in range(count)],
        metadatas=[{"chunk": i} for i in range(count)],
    )
    query = store.collection.query

    def observed_query(**kwargs):
        assert kwargs["n_results"] == expected
        return query(**kwargs)

    monkeypatch.setattr(store.collection, "query", observed_query)
    matches = store.search(f"garden AX-{expected - 1}", k)
    assert len(matches) == k
    assert matches[0]["chunk"] == expected - 1
