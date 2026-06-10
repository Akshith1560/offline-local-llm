#!/usr/bin/env python3
"""
Configuration management for the Offline LLM System
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """
    
    # Application
    app_name: str = "OfflineLLM"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    
    # LLM Configuration
    llm_framework: str = "ollama"  # ollama, vllm, or both
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama2"
    
    # vLLM Configuration
    vllm_model_path: str = "/models/llama-2-7b-hf"
    vllm_tensor_parallel_size: int = 1
    vllm_gpu_memory_utilization: float = 0.9
    vllm_max_num_seqs: int = 32
    
    # Vector Database
    vector_db_type: str = "chroma"
    vector_db_path: str = "./chroma_data"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Document Processing
    max_upload_size: int = 100  # MB
    allowed_extensions: str = "pdf,txt,doc,docx,md"
    chunk_size: int = 500
    chunk_overlap: int = 50
    
    # API Settings
    api_version: str = "v1"
    max_context_window: int = 4096
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.95
    
    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:8080"
    cors_allow_credentials: bool = True
    
    # Security
    api_key_enabled: bool = False
    api_key: str = ""
    
    # Performance
    request_timeout: int = 30
    batch_size: int = 32
    num_workers: int = 4
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 8001
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Create settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the settings instance"""
    return settings
