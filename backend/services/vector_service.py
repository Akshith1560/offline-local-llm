#!/usr/bin/env python3
"""
Vector Database Service
"""

import logging
from typing import List
import os

logger = logging.getLogger(__name__)


class VectorService:
    """
    Service for vector database operations
    """
    
    def __init__(self, db_path: str = "./chroma_data"):
        self.db_path = db_path
        self.client = None
        self.collection = None
        self._initialize_db()
    
    def _initialize_db(self):
        """Initialize vector database"""
        try:
            import chromadb
            
            os.makedirs(self.db_path, exist_ok=True)
            self.client = chromadb.PersistentClient(path=self.db_path)
            self.collection = self.client.get_or_create_collection(
                name="documents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Vector DB initialized at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize vector DB: {str(e)}")
            raise
    
    def add_documents(self, documents: List[str], ids: List[str], metadata: List[dict] = None):
        """Add documents to vector DB"""
        try:
            if metadata is None:
                metadata = [{} for _ in documents]
            
            self.collection.add(
                documents=documents,
                ids=ids,
                metadatas=metadata
            )
            logger.info(f"Added {len(documents)} documents to vector DB")
        except Exception as e:
            logger.error(f"Failed to add documents: {str(e)}")
            raise
    
    def search(self, query: str, k: int = 3) -> List[str]:
        """Search similar documents"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=k
            )
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            return []
    
    def delete_document(self, doc_id: str):
        """Delete a document"""
        try:
            self.collection.delete(ids=[doc_id])
            logger.info(f"Deleted document: {doc_id}")
        except Exception as e:
            logger.error(f"Failed to delete document: {str(e)}")
            raise
    
    def health_check(self) -> dict:
        """Health check"""
        try:
            count = self.collection.count()
            return {
                "status": "online",
                "document_count": count,
                "path": self.db_path
            }
        except Exception as e:
            logger.error(f"Vector DB health check failed: {str(e)}")
            return {"status": "offline", "error": str(e)}
