"""Regression tests for startup diagnostics and hardened document ingestion."""
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as platform
from services.knowledge import (
    EmbeddingUnavailableError,
    Knowledge,
    extract,
    sanitize_filename,
    search_terms,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("../../etc/passwd.txt", "passwd.txt"),
        ("C:\\Users\\demo\\notes\r\n.md", "notes.md"),
        ("report\x00.pdf", "report.pdf"),
        ("..", "document"),
        (".", "document"),
        ("   ", "document"),
    ],
)
def test_sanitize_filename(raw, expected):
    assert sanitize_filename(raw) == expected


def test_extract_strips_utf8_bom():
    text = extract("bom.txt", b"\xef\xbb\xbfQUARTZ-9001 details")
    assert text == "QUARTZ-9001 details"
    assert "quartz-9001" in search_terms(text)


@pytest.mark.parametrize("filename", ["corrupt.pdf", "corrupt.docx"])
def test_extract_normalizes_corrupt_binary_documents(filename):
    with pytest.raises(ValueError, match="Invalid or corrupted"):
        extract(filename, b"not-a-valid-archive-or-pdf")


def test_upload_error_mapping_and_health_diagnostics(tmp_path, monkeypatch):
    monkeypatch.setenv("VECTOR_DB_PATH", str(tmp_path / "vectors"))
    monkeypatch.setattr(platform, "KEY", "test-only-key")
    monkeypatch.setattr(platform, "ENGINE", "ollama")

    tags_payload = {"models": [{"name": "llama3.2"}, {"name": "nomic-embed-text:latest"}]}

    def handler(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json=tags_payload)
        return httpx.Response(404)

    with TestClient(platform.app) as client:
        original = platform.app.state.http
        platform.app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        headers = {"X-API-Key": "test-only-key"}
        try:
            health = client.get("/health").json()
            assert health["status"] == "ready"
            assert health["diagnostics"]["embedding_ready"] is True
            assert health["diagnostics"]["vector_store_ready"] is True
            assert health["diagnostics"]["indexed_documents"] == 0
            assert health["diagnostics"]["llm_framework"] == "ollama"

            # Corrupt PDF/DOCX must return 400 (bad input), not 503 (service error).
            bad_pdf = client.post(
                "/api/documents/upload",
                headers=headers,
                files={"file": ("broken.pdf", b"not-a-pdf", "application/pdf")},
            )
            assert bad_pdf.status_code == 400

            bad_docx = client.post(
                "/api/documents/upload",
                headers=headers,
                files={"file": ("broken.docx", b"not-a-docx", "application/octet-stream")},
            )
            assert bad_docx.status_code == 400

            # Missing embedding model must return 503, not 400.
            def missing_embed(self, texts):
                raise EmbeddingUnavailableError("Install the local embedding model before indexing")

            monkeypatch.setattr(Knowledge, "embed", missing_embed)
            missing = client.post(
                "/api/documents/upload",
                headers=headers,
                files={"file": ("valid.txt", b"Valid local note", "text/plain")},
            )
            assert missing.status_code == 503
            assert missing.json()["detail"] == "Local embedding model unavailable"

            # Successful upload sanitizes traversal and updates indexed_documents diagnostic count.
            monkeypatch.setattr(Knowledge, "embed", lambda self, texts: [[1.0, 0.0] for _ in texts])
            ok = client.post(
                "/api/documents/upload",
                headers=headers,
                files={"file": ("../../clean.txt", b"\xef\xbb\xbfHello private world", "text/plain")},
            )
            assert ok.status_code == 200
            docs = client.get("/api/documents", headers=headers).json()["documents"]
            assert docs[0]["filename"] == "clean.txt"
            assert client.get("/health").json()["diagnostics"]["indexed_documents"] == 1

            # When embedding model is absent from /api/tags, embedding_ready reports False.
            tags_payload["models"] = [{"name": "llama3.2"}]
            assert client.get("/health").json()["diagnostics"]["embedding_ready"] is False
        finally:
            client.portal.call(original.aclose)
