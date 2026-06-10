#!/usr/bin/env python3
"""
Ollama LLM Integration
"""

import httpx
import logging
from typing import List, AsyncGenerator
from config import settings
from .base import BaseLLM

logger = logging.getLogger(__name__)


class OllamaLLM(BaseLLM):
    """
    Ollama LLM implementation
    """
    
    def __init__(self, model_name: str = "llama2"):
        super().__init__(model_name)
        self.base_url = settings.ollama_host
        self.client = None
    
    async def initialize(self):
        """Initialize Ollama client"""
        try:
            self.client = httpx.AsyncClient(base_url=self.base_url)
            await self.health_check()
            self.is_initialized = True
            logger.info(f"Ollama initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Ollama: {str(e)}")
            raise
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> str:
        """Generate text using Ollama"""
        try:
            response = await self.client.post(
                "/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": temperature,
                    "top_p": top_p,
                    "num_predict": max_tokens
                },
                timeout=settings.request_timeout
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            logger.error(f"Generation error: {str(e)}")
            raise
    
    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> AsyncGenerator[str, None]:
        """Stream text generation"""
        try:
            async with self.client.stream(
                "POST",
                "/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": True,
                    "temperature": temperature,
                    "top_p": top_p,
                    "num_predict": max_tokens
                },
                timeout=settings.request_timeout
            ) as response:
                async for line in response.aiter_lines():
                    if line:
                        import json
                        data = json.loads(line)
                        chunk = data.get("response", "")
                        if chunk:
                            yield chunk
        except Exception as e:
            logger.error(f"Stream generation error: {str(e)}")
            raise
    
    async def list_models(self) -> List[str]:
        """List available models"""
        try:
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
        except Exception as e:
            logger.error(f"Failed to list models: {str(e)}")
            return []
    
    async def health_check(self) -> dict:
        """Check Ollama health"""
        try:
            response = await self.client.get("/")
            return {
                "status": "online" if response.status_code == 200 else "offline",
                "endpoint": self.base_url
            }
        except Exception as e:
            logger.error(f"Ollama health check failed: {str(e)}")
            return {"status": "offline", "error": str(e)}
    
    async def shutdown(self):
        """Shutdown Ollama client"""
        if self.client:
            await self.client.aclose()
            logger.info("Ollama client closed")
