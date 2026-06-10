#!/usr/bin/env python3
"""
vLLM Integration
"""

import logging
from typing import List, AsyncGenerator
from config import settings
from .base import BaseLLM

logger = logging.getLogger(__name__)


class VllmLLM(BaseLLM):
    """
    vLLM implementation for local model serving
    """
    
    def __init__(self, model_path: str = None):
        super().__init__(model_path or settings.vllm_model_path)
        self.model_path = model_path or settings.vllm_model_path
        self.llm = None
        self.sampling_params = None
    
    async def initialize(self):
        """Initialize vLLM engine"""
        try:
            from vllm import LLM, SamplingParams
            
            self.llm = LLM(
                model=self.model_path,
                tensor_parallel_size=settings.vllm_tensor_parallel_size,
                gpu_memory_utilization=settings.vllm_gpu_memory_utilization,
                max_num_seqs=settings.vllm_max_num_seqs
            )
            
            self.sampling_params = SamplingParams
            self.is_initialized = True
            logger.info(f"vLLM initialized with model: {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to initialize vLLM: {str(e)}")
            raise
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> str:
        """Generate text using vLLM"""
        try:
            sampling_params = self.sampling_params(
                temperature=temperature,
                top_p=top_p,
                max_tokens=max_tokens
            )
            
            outputs = self.llm.generate([prompt], sampling_params)
            return outputs[0].outputs[0].text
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
        """Stream text generation with vLLM"""
        try:
            sampling_params = self.sampling_params(
                temperature=temperature,
                top_p=top_p,
                max_tokens=max_tokens
            )
            
            # Note: vLLM doesn't have native async streaming
            # This is a workaround implementation
            outputs = self.llm.generate([prompt], sampling_params)
            text = outputs[0].outputs[0].text
            
            # Yield in chunks
            chunk_size = 50
            for i in range(0, len(text), chunk_size):
                yield text[i:i + chunk_size]
        except Exception as e:
            logger.error(f"Stream generation error: {str(e)}")
            raise
    
    async def list_models(self) -> List[str]:
        """List available models (local path)"""
        return [self.model_path]
    
    async def health_check(self) -> dict:
        """Check vLLM health"""
        try:
            if self.llm is not None:
                return {
                    "status": "online",
                    "model": self.model_path,
                    "engine": "vllm"
                }
            return {"status": "offline"}
        except Exception as e:
            logger.error(f"vLLM health check failed: {str(e)}")
            return {"status": "offline", "error": str(e)}
    
    async def shutdown(self):
        """Shutdown vLLM"""
        try:
            if self.llm:
                del self.llm
                logger.info("vLLM engine shutdown")
        except Exception as e:
            logger.error(f"Error during shutdown: {str(e)}")
