"""Credential handling and lifecycle safety for the cloud LLM adapter."""

import asyncio
import sys
import types

import pytest

from backend.config import settings
from backend.services.llm_service import LLMService, _CloudHandlerAdapter


@pytest.fixture
def cloud_handler_env(monkeypatch):
    created = []

    class FakeAsyncOpenAI:
        def __init__(self, *, api_key=None, base_url=None):
            self.api_key = api_key
            self.base_url = base_url
            self.closed = False
            self.list_error = None
            self.create_error = None
            self.close_error = None
            self.models = self
            self.chat = types.SimpleNamespace(completions=self)
            created.append(self)

        async def close(self):
            self.closed = True
            if self.close_error is not None:
                raise self.close_error

        async def list(self):
            if self.list_error is not None:
                raise self.list_error
            return types.SimpleNamespace(data=[types.SimpleNamespace(id="model-1")])

        async def create(self, **kwargs):
            if self.create_error is not None:
                raise self.create_error
            if kwargs.get("stream"):
                async def chunks():
                    yield types.SimpleNamespace(
                        choices=[
                            types.SimpleNamespace(
                                delta=types.SimpleNamespace(content="ok")
                            )
                        ]
                    )

                return chunks()
            return types.SimpleNamespace(
                choices=[
                    types.SimpleNamespace(
                        message=types.SimpleNamespace(content="ok")
                    )
                ]
            )

    fake_openai = types.ModuleType("openai")
    fake_openai.AsyncOpenAI = FakeAsyncOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_openai)
    for name in ("backend.models.cloud_handler", "models.cloud_handler"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    import backend.models.cloud_handler as cloud_handler_module

    return cloud_handler_module, created


@pytest.mark.parametrize("key", [None, "", "   "])
def test_cloud_handler_is_blocked_in_local_mode_without_constructing_client(
    monkeypatch, cloud_handler_env, key
):
    module, created = cloud_handler_env
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "local")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", key)

    with pytest.raises(ValueError, match="DEPLOYMENT_MODE=local"):
        module.CloudLLMHandler()

    assert created == []


def test_llm_service_cannot_override_local_mode_to_cloud(
    monkeypatch, cloud_handler_env
):
    _, created = cloud_handler_env
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "local")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", None)

    with pytest.raises(ValueError, match="DEPLOYMENT_MODE=local"):
        asyncio.run(LLMService.create(framework="cloud"))

    assert created == []


@pytest.mark.parametrize("key", [None, ""])
def test_llm_service_create_cloud_rejects_missing_key(
    monkeypatch, cloud_handler_env, key
):
    _, created = cloud_handler_env
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", key)

    with pytest.raises(ValueError, match="CLOUD_API_KEY"):
        asyncio.run(LLMService.create(framework="cloud"))

    assert created == []


def test_cloud_handler_passes_explicit_api_key(monkeypatch, cloud_handler_env):
    module, created = cloud_handler_env
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", "test-key-123")

    handler = module.CloudLLMHandler()

    assert handler.client is created[0]
    assert created[0].api_key == "test-key-123"
    assert created[0].base_url == settings.CLOUD_API_BASE_URL


def test_cloud_health_check_redacts_credentials(
    monkeypatch, cloud_handler_env, caplog
):
    module, created = cloud_handler_env
    secret = "plain-secret-key-98765"
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", secret)

    handler = module.CloudLLMHandler()
    created[0].list_error = RuntimeError(
        f"Incorrect API key provided: {secret}; "
        "Authorization: Bearer tok-abc.123; "
        "url=postgresql://user:dbpass@example/db?token=qtok"
    )

    with caplog.at_level("ERROR"):
        result = asyncio.run(handler.health_check())

    assert result["status"] == "unhealthy"
    error = result["error"]
    for leaked in (secret, "tok-abc.123", "dbpass", "qtok", "user:"):
        assert leaked not in error
        assert leaked not in caplog.text
    assert "REDACTED" in error


def test_cloud_generate_error_redacts_credentials(
    monkeypatch, cloud_handler_env, caplog
):
    module, created = cloud_handler_env
    secret = "plain-secret-key-98765"
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", secret)

    handler = module.CloudLLMHandler()
    created[0].create_error = RuntimeError(
        f"request failed for token={secret} with Bearer raw-bearer-token"
    )

    with caplog.at_level("ERROR"):
        with pytest.raises(RuntimeError) as excinfo:
            asyncio.run(handler.generate("hello"))

    rendered = str(excinfo.value)
    for leaked in (secret, "raw-bearer-token"):
        assert leaked not in rendered
        assert leaked not in caplog.text
    assert "REDACTED" in rendered


def test_cloud_handler_adapter_prefers_shutdown():
    class Handler:
        def __init__(self):
            self.shutdown_calls = 0
            self.close_calls = 0

        async def shutdown(self):
            self.shutdown_calls += 1

        async def close(self):
            self.close_calls += 1

    handler = Handler()
    asyncio.run(_CloudHandlerAdapter(handler).shutdown())

    assert handler.shutdown_calls == 1
    assert handler.close_calls == 0


def test_cloud_handler_adapter_falls_back_to_close():
    class Handler:
        def __init__(self):
            self.close_calls = 0

        def close(self):
            self.close_calls += 1

    handler = Handler()
    asyncio.run(_CloudHandlerAdapter(handler).shutdown())

    assert handler.close_calls == 1


def test_cloud_handler_adapter_shuts_down_real_handler(
    monkeypatch, cloud_handler_env
):
    module, created = cloud_handler_env
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", "test-key-123")

    handler = module.CloudLLMHandler()
    asyncio.run(_CloudHandlerAdapter(handler).shutdown())

    assert handler.client is None
    assert created[0].closed is True


def test_cloud_shutdown_redacts_provider_errors_and_releases_reference(
    monkeypatch, cloud_handler_env, caplog
):
    module, created = cloud_handler_env
    secret = "plain-secret-key-98765"
    monkeypatch.setattr(settings, "DEPLOYMENT_MODE", "cloud")
    monkeypatch.setattr(settings, "CLOUD_API_KEY", secret)
    handler = module.CloudLLMHandler()
    created[0].close_error = RuntimeError(f"close failed token={secret}")

    with caplog.at_level("ERROR"), pytest.raises(RuntimeError) as excinfo:
        asyncio.run(handler.shutdown())

    assert handler.client is None
    assert secret not in str(excinfo.value)
    assert secret not in caplog.text
    assert "REDACTED" in str(excinfo.value)


def test_local_settings_need_no_cloud_credentials():
    from backend.config import Settings

    local = Settings(_env_file=None)

    assert local.DEPLOYMENT_MODE == "local"
    local.validate_mode()
    assert local.CLOUD_API_KEY is None
    assert local.NEON_DATABASE_URL is None
