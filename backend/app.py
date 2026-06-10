#!/usr/bin/env python3
"""
Offline LLM System - FastAPI Backend
Main application entry point
"""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from config import settings
from models.base import LLMFactory
from services.llm_service import LLMService
from services.vector_service import VectorService
from services.document_service import DocumentService
from schemas.schemas import (
    ChatRequest, ChatResponse, HealthResponse,
    DocumentUploadResponse, ModelListResponse
)
from utils.logger import setup_logger

# Load environment variables
load_dotenv()

# Setup logging
logger = setup_logger(__name__)

# Global service instances
llm_service: LLMService = None
vector_service: VectorService = None
document_service: DocumentService = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager"""
    global llm_service, vector_service, document_service
    
    logger.info("Starting Offline LLM System...")
    
    try:
        # Initialize services
        llm_service = await LLMService.create(settings.llm_framework)
        vector_service = VectorService(settings.vector_db_path)
        document_service = DocumentService(vector_service)
        
        logger.info("All services initialized successfully")
        logger.info(f"LLM Framework: {settings.llm_framework}")
        logger.info(f"Current Model: {settings.ollama_model}")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {str(e)}")
        raise
    
    yield
    
    logger.info("Shutting down Offline LLM System...")
    # Cleanup if needed
    if llm_service:
        await llm_service.shutdown()


# Create FastAPI app
app = FastAPI(
    title="Offline Local LLM System",
    description="Secure, offline AI assistant with local knowledge base",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Health Check ====================

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Health check endpoint to verify system status
    """
    try:
        # Check LLM service
        llm_status = await llm_service.health_check()
        
        # Check vector database
        vector_status = vector_service.health_check()
        
        return HealthResponse(
            status="healthy",
            message="All systems operational",
            llm_framework=settings.llm_framework,
            current_model=settings.ollama_model,
            llm_service=llm_status,
            vector_db=vector_status
        )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthResponse(
            status="degraded",
            message=f"Health check warning: {str(e)}",
            llm_framework=settings.llm_framework
        )


# ==================== Chat Endpoints ====================

@app.post("/api/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Send a message to the LLM and get a response.
    Optionally includes context from uploaded documents.
    """
    try:
        logger.info(f"Chat request: {request.message[:50]}...")
        
        # Get relevant context from vector database if enabled
        context = ""
        if request.use_documents:
            docs = vector_service.search(request.message, k=request.num_documents)
            context = "\n".join([doc for doc in docs])
        
        # Build prompt with context
        full_prompt = request.message
        if context:
            full_prompt = f"Context:\n{context}\n\nQuestion: {request.message}"
        
        # Get LLM response
        response = await llm_service.generate(
            prompt=full_prompt,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p
        )
        
        logger.info(f"Response generated: {response[:50]}...")
        
        return ChatResponse(
            message=request.message,
            response=response,
            model=settings.ollama_model,
            context_used=len(context) > 0
        )
        
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/stream", tags=["Chat"])
async def chat_stream(request: ChatRequest):
    """
    Streaming endpoint for real-time response generation
    """
    try:
        logger.info(f"Streaming chat request: {request.message[:50]}...")
        
        # Get relevant context if needed
        context = ""
        if request.use_documents:
            docs = vector_service.search(request.message, k=request.num_documents)
            context = "\n".join([doc for doc in docs])
        
        full_prompt = request.message
        if context:
            full_prompt = f"Context:\n{context}\n\nQuestion: {request.message}"
        
        # Stream response
        async def generate():
            async for chunk in llm_service.generate_stream(
                prompt=full_prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            ):
                yield chunk
        
        return generate()
        
    except Exception as e:
        logger.error(f"Stream error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Document Endpoints ====================

@app.post("/api/documents/upload", response_model=DocumentUploadResponse, tags=["Documents"])
async def upload_document(file):
    """
    Upload and process a document for the knowledge base
    """
    try:
        logger.info(f"Document upload: {file.filename}")
        
        # Process document
        doc_id = await document_service.process_document(file)
        
        return DocumentUploadResponse(
            success=True,
            message=f"Document processed successfully",
            document_id=doc_id
        )
        
    except Exception as e:
        logger.error(f"Document upload error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/documents", tags=["Documents"])
async def list_documents():
    """
    List all uploaded documents
    """
    try:
        documents = document_service.list_documents()
        return {"documents": documents}
    except Exception as e:
        logger.error(f"List documents error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/documents/{doc_id}", tags=["Documents"])
async def delete_document(doc_id: str):
    """
    Delete a document from the knowledge base
    """
    try:
        success = document_service.delete_document(doc_id)
        return {"success": success, "message": "Document deleted"}
    except Exception as e:
        logger.error(f"Delete document error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Model Endpoints ====================

@app.get("/api/models", response_model=ModelListResponse, tags=["Models"])
async def list_models():
    """
    List available LLM models
    """
    try:
        models = await llm_service.list_models()
        return ModelListResponse(models=models)
    except Exception as e:
        logger.error(f"List models error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/models/switch", tags=["Models"])
async def switch_model(model_name: str):
    """
    Switch to a different LLM model
    """
    try:
        await llm_service.switch_model(model_name)
        logger.info(f"Switched to model: {model_name}")
        return {"success": True, "message": f"Switched to {model_name}"}
    except Exception as e:
        logger.error(f"Switch model error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Error Handlers ====================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
