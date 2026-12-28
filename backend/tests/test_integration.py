"""API integration with simulated model engines and real persistent sqlite-vec."""
import asyncio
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
        messages = payload.get("messages", [])
        user_content = messages[-1]["content"] if messages else ""
        if request.url.path == "/api/chat":
            incomplete = user_content == "truncate"
            content = "Local answer [1]" if "provider-cites" in user_content else "Local answer"
            lines = [{"message":{"content":content},"done":False}]
            if not incomplete:
                lines.append({"done":True})
            return httpx.Response(200, text="\n".join(json.dumps(x) for x in lines))
        stream_text = "vLLM answer [1]" if "provider-cites" in user_content else "vLLM answer"
        return httpx.Response(200, text="data: " + json.dumps({"choices":[{"delta":{"content":stream_text}}]}) + "\n\ndata: [DONE]\n\n")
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

def test_grounded_prompt_requires_trailing_first_source_citation(running):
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
    _, _, messages, _ = asyncio.run(platform.prepare(req))
    system = messages[0]["content"]
    assert "Cite the first relevant excerpt with [1]" in system
    assert "at the end of the answer" in system


def test_chat_appends_citation_when_model_omits(running):
    client, headers, _, _ = running
    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("synthetic.txt", b"Synthetic source marker: AMBER-2641.", "text/plain")},
    )
    assert upload.status_code == 200
    response = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "What is the synthetic marker?", "use_documents": True},
    )
    assert response.status_code == 200
    assert response.json()["response"] == "Local answer [1]"
    assert response.json()["context_used"] is True


def test_chat_does_not_duplicate_citation_when_present(running):
    client, headers, _, _ = running
    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("synthetic.txt", b"Synthetic source marker: AMBER-2641.", "text/plain")},
    )
    assert upload.status_code == 200
    response = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "provider-cites", "use_documents": True},
    )
    assert response.status_code == 200
    assert response.json()["response"] == "Local answer [1]"


def test_stream_appends_citation_when_model_omits(running):
    client, headers, _, _ = running
    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("synthetic.txt", b"Synthetic source marker: AMBER-2641.", "text/plain")},
    )
    assert upload.status_code == 200
    streamed = client.post(
        "/api/chat/stream",
        headers=headers,
        json={"message": "What is the synthetic marker?", "use_documents": True},
    )
    assert streamed.status_code == 200
    events = [json.loads(line) for line in streamed.text.splitlines()]
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    assert tokens == "Local answer [1]"
    done = [event for event in events if event["type"] == "done"][0]
    assert done["metrics"]["characters"] == len(tokens)


def test_stream_does_not_duplicate_citation_when_present(running):
    client, headers, _, _ = running
    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("synthetic.txt", b"Synthetic source marker: AMBER-2641.", "text/plain")},
    )
    assert upload.status_code == 200
    streamed = client.post(
        "/api/chat/stream",
        headers=headers,
        json={"message": "provider-cites", "use_documents": True},
    )
    assert streamed.status_code == 200
    events = [json.loads(line) for line in streamed.text.splitlines()]
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    assert tokens == "Local answer [1]"
    done = [event for event in events if event["type"] == "done"][0]
    assert done["metrics"]["characters"] == len(tokens)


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
