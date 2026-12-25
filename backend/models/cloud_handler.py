from typing import Any, AsyncGenerator, Dict, List
from openai import AsyncOpenAI
from backend.config import settings
from backend.models.base import BaseLLMHandler


class CloudLLMHandler(BaseLLMHandler):
    def __init__(self) -> None:
        settings.validate_mode()
        self.client = AsyncOpenAI(
            api_key=settings.CLOUD_API_KEY,
            base_url=settings.CLOUD_API_BASE_URL,
        )
        self.model = settings.DEFAULT_CLOUD_MODEL

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant.",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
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
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta

    async def list_models(self) -> List[str]:
        models = await self.client.models.list()
        return [m.id for m in models.data]

    async def health_check(self) -> Dict[str, Any]:
        try:
            await self.client.models.list()
            return {"status": "healthy", "mode": "cloud", "model": self.model}
        except Exception as exc:
            return {"status": "unhealthy", "mode": "cloud", "error": str(exc)}
