"""
Vector Database Service (Local ChromaDB + Cloud Neon pgvector)
"""

import logging
import os
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    from backend.config import settings
except ImportError:
    from config import settings  # type: ignore

try:
    from backend.utils.redaction import redact_sensitive
except ImportError:
    from utils.redaction import redact_sensitive  # type: ignore

logger = logging.getLogger(__name__)

_MIN_EMBEDDING_DIMS = 1
_MAX_EMBEDDING_DIMS = 16000
_ONNX_MODEL_FILES = (
    "config.json",
    "model.onnx",
    "special_tokens_map.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "vocab.txt",
)


def _ensure_default_embeddings_available() -> None:
    """Refuse to let Chroma's implicit ONNX model download from the network."""
    try:
        from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import (
            ONNXMiniLM_L6_V2,
        )

        model_dir = (
            Path(ONNXMiniLM_L6_V2.DOWNLOAD_PATH) / ONNXMiniLM_L6_V2.EXTRACTED_FOLDER_NAME
        )
    except Exception:
        model_dir = (
            Path.home() / ".cache" / "chroma" / "onnx_models" / "all-MiniLM-L6-v2" / "onnx"
        )
    if any(not (model_dir / name).is_file() for name in _ONNX_MODEL_FILES):
        raise RuntimeError(
            "Offline mode: Chroma's default ONNX embedding model is not cached at "
            f"{model_dir}; refusing to download it remotely. Pre-populate the cache "
            "or supply explicit embeddings."
        )


def _sensitive_values() -> tuple[str, ...]:
    values: list[str] = []
    for attr in ("NEON_DATABASE_URL", "CLOUD_API_KEY"):
        raw = getattr(settings, attr, None)
        if isinstance(raw, str) and raw:
            values.append(raw)
            if attr == "CLOUD_API_KEY" and raw.strip() and raw.strip() != raw:
                values.append(raw.strip())
            if attr == "NEON_DATABASE_URL":
                try:
                    password = urlsplit(raw).password
                except ValueError:
                    password = None
                if password:
                    values.append(password)
    return tuple(values)


def _redacted_exception(exc: Exception, action: str) -> Exception:
    message = redact_sensitive(str(exc) or type(exc).__name__, _sensitive_values())
    logger.error("%s: %s", action, message)
    try:
        return type(exc)(message)
    except Exception:
        return RuntimeError(message)


def _validated_embedding_dims() -> int:
    raw = getattr(settings, "EMBEDDING_DIMENSIONS", 1536)
    dims = int(raw)
    if dims < _MIN_EMBEDDING_DIMS or dims > _MAX_EMBEDDING_DIMS:
        raise ValueError(
            f"EMBEDDING_DIMENSIONS must be between {_MIN_EMBEDDING_DIMS} and {_MAX_EMBEDDING_DIMS}, got {dims}"
        )
    return dims


class VectorService:
    """Service for vector database operations"""

    def __init__(self, db_path: str = "./chroma_data"):
        self.db_path = getattr(settings, "CHROMA_PERSIST_DIR", None) or db_path
        self.is_cloud = bool(getattr(settings, "is_cloud", False))
        self.client = None
        self.collection = None
        self.embed_client = None
        self._initialize_db()

    def _initialize_db(self):
        """Initialize vector database"""
        if self.is_cloud:
            self._initialize_neon()
            return

        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            os.makedirs(self.db_path, exist_ok=True)
            self.client = chromadb.PersistentClient(
                path=self.db_path,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self.collection = self.client.get_or_create_collection(
                name="documents",
                metadata={"hnsw:space": "cosine"},
            )
            logger.info("Vector DB initialized at %s", self.db_path)
        except Exception as e:
            logger.error("Failed to initialize ChromaDB: %s", redact_sensitive(e))
            raise

    def _get_neon_conn(self, register_vec: bool = True):
        if not self.is_cloud:
            raise RuntimeError("Neon pgvector is disabled when DEPLOYMENT_MODE=local")

        import psycopg
        from pgvector.psycopg import register_vector

        db_url = getattr(settings, "NEON_DATABASE_URL", None)
        if not db_url:
            raise ValueError("NEON_DATABASE_URL is required when DEPLOYMENT_MODE=cloud")
        conn = None
        try:
            conn = psycopg.connect(db_url, prepare_threshold=None)
            if register_vec:
                register_vector(conn)
            return conn
        except Exception as exc:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    logger.warning("Failed to close vector DB connection after setup failure")
            raise _redacted_exception(
                exc, "Failed to connect to vector database"
            ) from None

    def _initialize_neon(self):
        """Initialize Neon pgvector extension and chunks table"""
        if not self.is_cloud:
            raise RuntimeError("Neon pgvector is disabled when DEPLOYMENT_MODE=local")

        from openai import OpenAI

        api_key = getattr(settings, "CLOUD_API_KEY", None)
        base_url = getattr(settings, "CLOUD_API_BASE_URL", None)
        if not api_key:
            raise ValueError("CLOUD_API_KEY is required when DEPLOYMENT_MODE=cloud")

        dims = _validated_embedding_dims()
        try:
            self.embed_client = OpenAI(api_key=api_key, base_url=base_url)

            with self._get_neon_conn(register_vec=False) as conn:
                with conn.cursor() as cur:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    cur.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS document_chunks (
                            id BIGSERIAL PRIMARY KEY,
                            doc_id TEXT NOT NULL,
                            content TEXT NOT NULL,
                            embedding VECTOR({dims}),
                            metadata JSONB DEFAULT '{{}}'::jsonb
                        );
                        """
                    )
                conn.commit()
        except Exception as exc:
            try:
                self.close()
            except Exception:
                pass
            raise _redacted_exception(
                exc, "Failed to initialize vector database"
            ) from None
        logger.info("Vector DB initialized in cloud mode (Neon pgvector)")

    def close(self) -> None:
        """Close optional database and embedding clients, even if one close fails."""
        clients = (self.embed_client, self.client)
        self.embed_client = None
        self.client = None
        errors = []
        for client in clients:
            close_fn = getattr(client, "close", None) if client is not None else None
            if callable(close_fn):
                try:
                    close_fn()
                except Exception as exc:
                    errors.append(exc)
        if errors:
            raise _redacted_exception(errors[0], "Failed to close vector database client")

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if not self.is_cloud:
            raise RuntimeError("Cloud embeddings are disabled when DEPLOYMENT_MODE=local")
        model = getattr(settings, "CLOUD_EMBEDDING_MODEL", "gemini-embedding-001")
        dims = _validated_embedding_dims()
        resp = self.embed_client.embeddings.create(
            model=model,
            input=texts,
            dimensions=dims,
        )
        return [item.embedding for item in resp.data]

    def add_documents(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        if not texts:
            return []
        doc_ids = ids if ids is not None else [str(uuid.uuid4()) for _ in texts]
        metas = metadatas if metadatas is not None else [{} for _ in texts]
        if len(doc_ids) != len(texts):
            raise ValueError("ids length must match texts length")
        if len(metas) != len(texts):
            raise ValueError("metadatas length must match texts length")

        if not self.is_cloud:
            _ensure_default_embeddings_available()
            try:
                self.collection.add(documents=texts, metadatas=metas, ids=doc_ids)
            except Exception as exc:
                raise _redacted_exception(
                    exc, "Failed to add documents to vector database"
                ) from None
            return doc_ids

        from psycopg.types.json import Jsonb

        try:
            vectors = self._embed(texts)
            with self._get_neon_conn() as conn:
                with conn.cursor() as cur:
                    for doc_id, text, vec, meta in zip(
                        doc_ids, texts, vectors, metas, strict=True
                    ):
                        cur.execute(
                            """
                            INSERT INTO document_chunks (doc_id, content, embedding, metadata)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (doc_id, text, vec, Jsonb(meta)),
                        )
                conn.commit()
        except Exception as exc:
            raise _redacted_exception(
                exc, "Failed to add documents to vector database"
            ) from None
        return doc_ids

    def query(self, query_text: str, n_results: int = 5) -> list[dict[str, Any]]:
        if n_results <= 0:
            return []
        if not self.is_cloud:
            _ensure_default_embeddings_available()
            try:
                res = self.collection.query(
                    query_texts=[query_text], n_results=n_results
                )
            except Exception as exc:
                raise _redacted_exception(
                    exc, "Failed to query vector database"
                ) from None
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            return [
                {"content": doc, "metadata": meta or {}, "score": float(dist)}
                for doc, meta, dist in zip(docs, metas, dists)
            ]

        try:
            q_vec = self._embed([query_text])[0]
            with self._get_neon_conn() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT doc_id, content, metadata, (embedding <=> %s::vector) AS distance
                    FROM document_chunks
                    ORDER BY distance ASC
                    LIMIT %s
                    """,
                    (q_vec, n_results),
                )
                rows = cur.fetchall()
        except Exception as exc:
            raise _redacted_exception(
                exc, "Failed to query vector database"
            ) from None
        return [
            {
                "doc_id": r[0],
                "content": r[1],
                "metadata": r[2] or {},
                "score": float(r[3]),
            }
            for r in rows
        ]
