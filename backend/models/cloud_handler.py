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


class CloudLLMHandler(_BaseLLMHandler):  # type: ignore[misc,valid-type]
    """OpenAI-compatible cloud LLM handler (Gemini, Groq, Together, etc.)."""

    def __init__(self, model: Optional[str] = None) -> None:
        settings.validate_mode()
        self.client: Optional[AsyncOpenAI] = None
        self.model: str = model or settings.DEFAULT_CLOUD_MODEL
        self._init_client()

    def _init_client(self) -> None:
        if self.client is None:
            self.client = AsyncOpenAI(
                api_key=settings.CLOUD_API_KEY,
                base_url=settings.CLOUD_API_BASE_URL,
            )

    async def initialize(self) -> None:
        self._init_client()

    async def shutdown(self) -> None:
        if self.client is not None:
            await self.client.close()
            self.client = None

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant.",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        self._init_client()
        assert self.client is not None
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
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
        models = await self.client.models.list()
        return [m.id for m in models.data]

    async def health_check(self) -> Dict[str, Any]:
        try:
            await self.list_models()
            return {"status": "healthy", "mode": "cloud", "model": self.model}
        except Exception as exc:
            return {"status": "unhealthy", "mode": "cloud", "error": str(exc)}
