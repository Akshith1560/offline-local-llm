#!/usr/bin/env python3
"""
Document Processing Service
"""

import logging
from typing import List
import uuid

logger = logging.getLogger(__name__)


class DocumentService:
    """
    Service for document processing and management
    """
    
    def __init__(self, vector_service):
        self.vector_service = vector_service
        self.documents_metadata = {}
    
    async def process_document(self, file) -> str:
        """Process an uploaded document"""
        try:
            doc_id = str(uuid.uuid4())
            filename = file.filename
            
            # Read file content
            content = await file.read()
            text = self._extract_text(filename, content)
            
            # Split into chunks
            chunks = self._chunk_text(text)
            
            # Create IDs for each chunk
            chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
            
            # Add to vector DB
            metadata = [{"filename": filename, "chunk": i} for i in range(len(chunks))]
            self.vector_service.add_documents(chunks, chunk_ids, metadata)
            
            # Store metadata
            self.documents_metadata[doc_id] = {
                "filename": filename,
                "chunk_count": len(chunks),
                "size": len(content)
            }
            
            logger.info(f"Document processed: {filename} ({doc_id})")
            return doc_id
        except Exception as e:
            logger.error(f"Document processing failed: {str(e)}")
            raise
    
    def _extract_text(self, filename: str, content: bytes) -> str:
        """Extract text from various file formats"""
        try:
            if filename.endswith(".txt"):
                return content.decode("utf-8")
            elif filename.endswith(".pdf"):
                try:
                    import PyPDF2
                    pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text()
                    return text
                except:
                    logger.warning("PDF extraction failed, treating as binary")
                    return content.decode("utf-8", errors="ignore")
            elif filename.endswith(".md"):
                return content.decode("utf-8")
            else:
                return content.decode("utf-8", errors="ignore")
        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}")
            raise
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append(text[start:end])
            start = end - overlap if end < len(text) else len(text)
        
        return chunks
    
    def list_documents(self) -> List[dict]:
        """List all documents"""
        return [
            {"id": doc_id, **metadata}
            for doc_id, metadata in self.documents_metadata.items()
        ]
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document"""
        try:
            # Delete all chunks from vector DB
            # This is a simplified version - in production, you'd track chunk IDs
            if doc_id in self.documents_metadata:
                del self.documents_metadata[doc_id]
            logger.info(f"Document deleted: {doc_id}")
            return True
        except Exception as e:
            logger.error(f"Delete failed: {str(e)}")
            return False
