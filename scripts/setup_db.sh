#!/bin/bash

# Setup script for vector database (supports sqlite_vec or legacy chroma)
set -euo pipefail

BACKEND="${VECTOR_STORE_BACKEND:-chroma}"
echo "Setting up Vector Database (backend=${BACKEND})..."

# Create necessary directories
mkdir -p uploads logs

if [[ "${BACKEND}" == "sqlite_vec" ]]; then
  DB_DIR="${VECTOR_DB_PATH:-./private_data}"
  mkdir -p "${DB_DIR}"
  echo "✓ Directories created"
  DB_DIR="${DB_DIR}" python3 << 'EOF'
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "backend"))
from services.sqlite_vector_store import SqliteVecClient, verify_deep

db_dir = os.environ["DB_DIR"]
client = SqliteVecClient(path=db_dir)
try:
    client.get_or_create_collection("documents")
    verify_deep(client.db_path)
    print(f"✓ sqlite-vec database initialized at {client.db_path}")
finally:
    client.close()
EOF
else
  mkdir -p chroma_data
  echo "✓ Directories created"
  python3 << 'EOF'
import chromadb
import os

db_path = './chroma_data'
os.makedirs(db_path, exist_ok=True)

client = chromadb.PersistentClient(path=db_path)
collection = client.get_or_create_collection(
    name="documents",
    metadata={"hnsw:space": "cosine"}
)
print(f"✓ ChromaDB database initialized at {db_path}")
EOF
fi

echo "✓ Vector database setup complete"
