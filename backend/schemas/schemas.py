#!/usr/bin/env python3
"""
Pydantic schemas for API requests and responses
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ChatRequest(BaseModel):
    """Chat request schema"""
    message: str = Field(..., min_length=1, max_length=4096)
    use_documents: bool = False
    num_documents: int = Field(3, ge=1, le=10)
    max_tokens: int = Field(2048, ge=1, le=8192)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    top_p: float = Field(0.95, ge=0.0, le=1.0)

    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is machine learning?",
                "use_documents": True,
                "num_documents": 3,
                "max_tokens": 2048,
                "temperature": 0.7,
                "top_p": 0.95
            }
        }


class ChatResponse(BaseModel):
    """Chat response schema"""
    message: str
    response: str
    model: str
    context_used: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is machine learning?",
                "response": "Machine learning is a subset of artificial intelligence...",
                "model": "llama2",
                "context_used": True,
                "timestamp": "2024-01-10T10:30:00"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    message: str = "System operational"
    llm_framework: str = ""
    current_model: str = ""
    llm_service: Optional[dict] = None
    vector_db: Optional[dict] = None


class DocumentUploadResponse(BaseModel):
    """Document upload response"""
    success: bool
    message: str
    document_id: Optional[str] = None
    chunk_count: Optional[int] = None


class DocumentInfo(BaseModel):
    """Document information"""
    id: str
    filename: str
    upload_date: datetime
    chunk_count: int
    file_size: int


class ModelListResponse(BaseModel):
    """Model list response"""
    models: List[str] = []
    current_model: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "models": ["llama2", "mistral", "neural-chat"],
                "current_model": "llama2"
            }
        }


class ErrorResponse(BaseModel):
    """Error response schema"""
    detail: str
    status_code: int
