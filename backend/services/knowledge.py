"""Persistent local embeddings; no implicit embedding downloads."""
import hashlib
import io
import re
import threading
import uuid
from pathlib import PurePath

import httpx


class EmbeddingUnavailableError(RuntimeError):
    """Raised when the configured local embedding model or service is unavailable."""


def sanitize_filename(filename):
    name = (filename or "").replace("\\", "/").split("/")[-1]
    name = re.sub(r"[\x00-\x1f\x7f]+", "", name).strip()
    if name in {"", ".", ".."}:
        return "document"
    return name[:200]


def extract(filename, data):
    suffix = PurePath(sanitize_filename(filename).lower()).suffix
    if suffix in {".txt", ".md"}:
        return data.decode("utf-8-sig")
    if suffix == ".pdf":
        from pypdf import PdfReader
        try:
            return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
        except Exception as exc:
            raise ValueError("Invalid or corrupted PDF document") from exc
    if suffix == ".docx":
        from docx import Document
        try:
            return "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
        except Exception as exc:
            raise ValueError("Invalid or corrupted DOCX document") from exc
    raise ValueError("Unsupported file")

def chunks(text, size=900, overlap=100):
    if not 0 <= overlap < size:
        raise ValueError("Invalid overlap")
    text = text.strip()
    if not text:
        raise ValueError("Empty document")
    result = []
    for start in range(0, len(text), size-overlap):
        result.append(text[start:start+size])
        if start+size >= len(text):
            break
    if len(result) > 500:
        raise ValueError("Too many chunks")
    return result

def search_terms(text):
    return set(re.findall(r"[^\W_]+(?:[-.][^\W_]+)*", text.casefold()))


def rerank(matches, query, limit):
    terms = search_terms(query)
    if not terms:
        return matches[:limit]
    # Keep semantic similarity as the primary signal and reward exact identifiers.
    identifiers = {term for term in terms if any(c.isdigit() for c in term)}
    def score(match):
        words = search_terms(match["text"])
        lexical = len(words & terms) / len(terms)
        exact = len(words & identifiers)
        return match["distance"] - 0.25 * lexical - 0.15 * min(exact, 2)
    return sorted(matches, key=score)[:limit]


class Knowledge:
    def __init__(self, path, model, origin):
        import chromadb
        from chromadb.config import Settings
        self.model, self.origin = model, origin
        if "cloud" in model.lower() or "://" in model:
            raise ValueError("Embedding model must be local")
        self.lock = threading.RLock()
        self.client = chromadb.PersistentClient(path=path, settings=Settings(anonymized_telemetry=False))
        name = "private_" + hashlib.sha256(model.encode()).hexdigest()[:16]
        self.collection = self.client.get_or_create_collection(
            name, embedding_function=None, metadata={"hnsw:space": "cosine"})

    def embed(self, texts):
        with httpx.Client(timeout=180, trust_env=False) as client:
            tags = client.get(self.origin + "/api/tags")
            tags.raise_for_status()
            names = {m["name"] for m in tags.json()["models"]}
            if self.model not in names and self.model + ":latest" not in names:
                raise EmbeddingUnavailableError("Install the local embedding model before indexing")
            vectors = []
            for offset in range(0, len(texts), 16):
                response = client.post(self.origin + "/api/embed",
                    json={"model": self.model, "input": texts[offset:offset+16]})
                response.raise_for_status()
                vectors.extend(response.json()["embeddings"])
            if len(vectors) != len(texts):
                raise EmbeddingUnavailableError("Embedding count mismatch")
            return vectors

    def add(self, filename, data):
        filename = sanitize_filename(filename)
        parts = chunks(extract(filename, data))
        doc_id = str(uuid.uuid4())
        vectors = self.embed(parts)
        with self.lock:
            self.collection.add(ids=[f"{doc_id}_{i}" for i in range(len(parts))],
                documents=parts, embeddings=vectors,
                metadatas=[{"doc_id": doc_id, "filename": filename, "chunk": i} for i in range(len(parts))])
        return doc_id

    def list(self):
        with self.lock:
            metadata = self.collection.get(include=["metadatas"])["metadatas"] or []
        docs = {}
        for item in metadata:
            doc = docs.setdefault(item["doc_id"], {"id": item["doc_id"], "filename": item["filename"], "chunk_count": 0})
            doc["chunk_count"] += 1
        return list(docs.values())

    def delete(self, doc_id):
        with self.lock:
            found = self.collection.get(where={"doc_id": doc_id}, include=[])["ids"]
            if not found:
                return False
            self.collection.delete(ids=found)
            return True

    def search(self, query, k):
        with self.lock:
            count = self.collection.count()
            if not count:
                return []
        vector = self.embed([query])
        with self.lock:
            count = self.collection.count()
            if not count:
                return []
            result = self.collection.query(query_embeddings=vector, n_results=min(max(20, k * 4), count),
                include=["documents", "metadatas", "distances"])
        matches = [{**m, "text": text, "distance": float(distance)}
                for m, text, distance in zip(result["metadatas"][0], result["documents"][0], result["distances"][0])]
        return rerank(matches, query, k)
