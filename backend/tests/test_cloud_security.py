"""Startup configuration and documented cloud forwarding contract."""
from pathlib import Path
import runpy
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
ORIGIN = "https://studio-8000.app.github.dev"


def load(monkeypatch, origin=ORIGIN, key="x" * 32, mode="1"):
    monkeypatch.setenv("CLOUD_MODE", mode)
    monkeypatch.setenv("CLOUD_ORIGIN", origin)
    monkeypatch.setenv("API_KEY", key)
    return runpy.run_path(str(BACKEND / "app.py"))


@pytest.mark.parametrize("key", ["", "x" * 31])
def test_cloud_key_length(monkeypatch, key):
    with pytest.raises(ValueError, match="at least 32"):
        load(monkeypatch, key=key)


@pytest.mark.parametrize("origin", ["http://studio.example", "https://*.example", "https://studio.example/path"])
def test_exact_origin(monkeypatch, origin):
    with pytest.raises(ValueError, match="one exact HTTPS origin"):
        load(monkeypatch, origin)


def test_origin_requires_cloud(monkeypatch):
    with pytest.raises(ValueError, match="requires CLOUD_MODE"):
        load(monkeypatch, mode="0")


def test_forwarded_writes(monkeypatch):
    settings = load(monkeypatch, ORIGIN + "/")
    assert settings["CLOUD_ORIGIN"] == ORIGIN
    app = settings["app"]

    @app.api_route("/api/contract", methods=["POST", "DELETE"])
    def contract():
        return {"accepted": True}

    client = TestClient(app, base_url="https://localhost:8000")
    headers = {"X-API-Key": settings["KEY"], "Origin": "http://localhost:8000",
               "Sec-Fetch-Site": "same-origin"}
    for method in ("POST", "DELETE"):
        response = client.request(method, "/api/contract", headers=headers)
        assert response.status_code == 200
        assert response.json() == {"accepted": True}


def test_defense_in_depth_security_headers(monkeypatch):
    mod = load(monkeypatch, origin="", key="", mode="0")
    with TestClient(mod["app"]) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.headers["x-content-type-options"] == "nosniff"
        assert res.headers["x-frame-options"] == "DENY"
        assert res.headers["referrer-policy"] == "no-referrer"
        assert res.headers["cache-control"] == "no-store"


def test_render_exact_host_requires_authenticated_cloud(monkeypatch):
    host = "private-studio.onrender.com"
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", host)
    assert host not in load(monkeypatch, origin="", key="", mode="0")["ALLOWED_HOSTS"]
    with pytest.raises(ValueError, match="API key"):
        load(monkeypatch, origin="", key="")
    mod = load(monkeypatch, origin="")
    assert mod["CLOUD_ORIGIN"] == "https://" + host
    client = TestClient(mod["app"], base_url=mod["CLOUD_ORIGIN"])
    assert client.get("/api/models").status_code == 401
    assert client.get("/missing").status_code == 404
    assert client.get("/missing", headers={"Host": "other.onrender.com"}).status_code == 400
    assert host not in load(monkeypatch)["ALLOWED_HOSTS"]


@pytest.mark.parametrize("host", ["", "*.onrender.com", "host.onrender.com.example", "bad/path.onrender.com"])
def test_render_rejects_invalid_hostname(monkeypatch, host):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", host)
    with pytest.raises(ValueError, match="exact service hostname"):
        load(monkeypatch, origin="")


@pytest.mark.parametrize("available", [False, True])
def test_render_health_distinguishes_host_from_model_readiness(monkeypatch, available):
    from fastapi import HTTPException

    host = "private-studio.onrender.com"
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", host)
    monkeypatch.setenv("LLM_FRAMEWORK", "ollama")
    mod = load(monkeypatch, origin="")

    async def models(engine):
        if not available:
            raise HTTPException(503, "Local model engine unavailable")
        return ["local-model"]

    monkeypatch.setitem(mod["health"].__globals__, "models", models)
    client = TestClient(mod["app"], base_url=f"https://{host}")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["authentication_enabled"] is True
    assert response.json()["status"] == ("ready" if available else "degraded")
    assert client.get("/health", headers={"Host": "other.onrender.com"}).status_code == 400
    assert client.get("/api/models").status_code == 401
