"""API integration with simulated model engines and real persistent Chroma."""
import json
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as platform
from services.knowledge import Knowledge

@pytest.fixture
def running(tmp_path, monkeypatch):
    monkeypatch.setenv("VECTOR_DB_PATH", str(tmp_path / "vectors"))
    monkeypatch.setattr(platform, "KEY", "test-only-key")
    monkeypatch.setattr(platform, "ENGINE", "both")
    monkeypatch.setattr(Knowledge, "embed", lambda self, texts: [[1.0, 0.0] for _ in texts])
    seen = []
    def handler(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models":[{"name":"llama3.2"},{"name":"nomic-embed-text:latest"},{"name":"remote:cloud"}]})
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data":[{"id":"local-vllm"}]})
        payload = json.loads(request.content)
        seen.append(payload)
        if request.url.path == "/api/chat":
            incomplete = payload["messages"][-1]["content"] == "truncate"
            lines = [{"message":{"content":"Local answer"},"done":False}]
            if not incomplete:
                lines.append({"done":True})
            return httpx.Response(200, text="\n".join(json.dumps(x) for x in lines))
        return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"vLLM answer"}}]}\n\ndata: [DONE]\n\n')
    with TestClient(platform.app) as client:
        original = platform.app.state.http
        fake = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        platform.app.state.http = fake
        try:
            yield client, {"X-API-Key":"test-only-key"}, seen, tmp_path
        finally:
            client.portal.call(original.aclose)

def test_auth_host_and_models(running):
    client, headers, _, _ = running
    assert client.get("/api/models").status_code == 401
    assert client.get("/api/models", headers={**headers,"Host":"evil.example"}).status_code == 400
    assert client.get("/api/models", headers={**headers,"Origin":"https://evil.example"}).status_code == 403
    assert client.get("/api/models", headers=headers).json()["engines"] == {"ollama":["llama3.2"],"vllm":["local-vllm"]}
    assert client.get("/").status_code == 200

def test_chat_stream_history_and_errors(running):
    client, headers, seen, _ = running
    response = client.post("/api/chat", headers=headers, json={"message":"hello","history":[{"role":"user","content":"My test name is Iris"}]})
    assert response.status_code == 200
    assert response.json()["response"] == "Local answer"
    assert seen[-1]["messages"][1]["content"] == "My test name is Iris"
    response = client.post("/api/chat/stream", headers=headers,json={"message":"hello","engine":"vllm","model":"local-vllm"})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[-1]["type"] == "done"
    assert events[-1]["metrics"]["characters"] == 11
    broken = client.post("/api/chat/stream", headers=headers,json={"message":"truncate"})
    assert json.loads(broken.text.splitlines()[-1])["type"] == "error"
    assert client.post("/api/chat", headers=headers,json={"message":"hello","model":"remote:cloud"}).status_code == 400

@pytest.mark.asyncio
async def test_grounded_prompt_requires_trailing_first_source_citation(running):
    client, headers, _, _ = running
    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (
            "fixture.txt",
            b"The garden project AX-102 has a blue gate.",
            "text/plain",
        )},
    )
    assert upload.status_code == 200
    req = platform.ChatRequest(
        message="Quote only the exact sentence about AX-102 followed by its bracketed source number.",
        use_documents=True,
    )
    _, _, messages, _ = await platform.prepare(req)
    system = messages[0]["content"]
    assert "Cite the first relevant excerpt with [1]" in system
    assert "at the end of the answer" in system


def test_persistent_document_lifecycle(running):
    client, headers, _, tmp = running
    upload = client.post("/api/documents/upload", headers=headers, files={"file":("fixture.txt",b"The test reference code is QUARTZ-5931.","text/plain")})
    assert upload.status_code == 200, upload.text
    doc_id = upload.json()["document_id"]
    reopened = Knowledge(str(tmp / "vectors"),platform.EMBED,platform.OLLAMA)
    assert reopened.list()[0]["id"] == doc_id
    chat = client.post("/api/chat",headers=headers,json={"message":"What is the reference code?","use_documents":True}).json()
    assert chat["sources"][0]["doc_id"] == doc_id
    assert "QUARTZ-5931" in chat["sources"][0]["text"]
    assert client.delete("/api/documents/"+doc_id,headers=headers).status_code == 200
    assert reopened.list() == []
    assert client.delete("/api/documents/"+doc_id,headers=headers).status_code == 404
    assert client.post("/api/documents/upload",headers=headers,files={"file":("bad.exe",b"x")}).status_code == 400
