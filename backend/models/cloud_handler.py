import inspect
import logging
from typing import Any, AsyncGenerator, Dict, List, Optional
from openai import AsyncOpenAI

try:
    from backend.config import settings
except ImportError:
    from config import settings  # type: ignore

try:
    from backend.models.base import BaseLLM as _BaseLLMHandler
except ImportError:
    try:
        from backend.models.base import BaseLLMHandler as _BaseLLMHandler  # type: ignore
    except ImportError:
        _BaseLLMHandler = object  # type: ignore

try:
    from backend.utils.redaction import redact_sensitive
except ImportError:
    from utils.redaction import redact_sensitive  # type: ignore

logger = logging.getLogger(__name__)


def _ensure_cloud_mode() -> None:
    if not getattr(settings, "is_cloud", False):
        raise ValueError(
            "Cloud LLM handler is disabled when DEPLOYMENT_MODE=local"
        )
    settings.validate_mode()


def _required_api_key() -> str:
    api_key = getattr(settings, "CLOUD_API_KEY", None)
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("CLOUD_API_KEY is required when using the cloud LLM handler")
    return api_key.strip()


def _safe_error(exc: Exception) -> str:
    api_key = getattr(settings, "CLOUD_API_KEY", None)
    secrets: tuple[str, ...] = ()
    if isinstance(api_key, str) and api_key.strip():
        secrets = (api_key, api_key.strip())
    return redact_sensitive(str(exc) or type(exc).__name__, secrets)


def _raise_redacted(exc: Exception, action: str) -> None:
    message = _safe_error(exc)
    logger.error("%s: %s", action, message)
    try:
        redacted = type(exc)(message)
    except Exception:
        redacted = RuntimeError(message)
    raise redacted from None


class CloudLLMHandler(_BaseLLMHandler):  # type: ignore[misc,valid-type]
    """OpenAI-compatible cloud LLM handler (Gemini, Groq, Together, etc.)."""

    def __init__(self, model: Optional[str] = None) -> None:
        _ensure_cloud_mode()
        self.client: Optional[AsyncOpenAI] = None
        self.model: str = model or settings.DEFAULT_CLOUD_MODEL
        self._init_client()

    def _init_client(self) -> None:
        _ensure_cloud_mode()
        if self.client is None:
            api_key = _required_api_key()
            try:
                self.client = AsyncOpenAI(
                    api_key=api_key,
                    base_url=settings.CLOUD_API_BASE_URL,
                )
            except Exception as exc:
                _raise_redacted(exc, "Failed to initialize cloud LLM client")

    async def initialize(self) -> None:
        self._init_client()

    async def shutdown(self) -> None:
        client, self.client = self.client, None
        if client is None:
            return
        close_fn = getattr(client, "close", None) or getattr(client, "aclose", None)
        if callable(close_fn):
            try:
                result = close_fn()
                if inspect.isawaitable(result):
                    await result
            except Exception as exc:
                _raise_redacted(exc, "Failed to close cloud LLM client")

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant.",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        self._init_client()
        assert self.client is not None
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            _raise_redacted(exc, "Cloud LLM generation failed")
        return response.choices[0].message.content or ""

    async def stream(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant.",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncGenerator[str, None]:
        self._init_client()
        assert self.client is not None
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            async for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as exc:
            _raise_redacted(exc, "Cloud LLM streaming failed")

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant.",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncGenerator[str, None]:
        async for token in self.stream(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            yield token

    async def list_models(self) -> List[str]:
        self._init_client()
        assert self.client is not None
        try:
            models = await self.client.models.list()
        except Exception as exc:
            _raise_redacted(exc, "Cloud LLM model listing failed")
        return [m.id for m in models.data]

    async def health_check(self) -> Dict[str, Any]:
        try:
            await self.list_models()
            return {"status": "healthy", "mode": "cloud", "model": self.model}
        except Exception as exc:
            message = _safe_error(exc)
            logger.error("Cloud LLM health check failed: %s", message)
            return {"status": "unhealthy", "mode": "cloud", "error": message}
