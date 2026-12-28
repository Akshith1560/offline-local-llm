#!/bin/bash

# Setup script for embedded sqlite-vec vector database (zero chromadb / orjson)
set -euo pipefail

BACKEND="${VECTOR_STORE_BACKEND:-sqlite_vec}"
if [[ "${BACKEND}" != "sqlite_vec" ]]; then
  echo "✗ Unsupported VECTOR_STORE_BACKEND=${BACKEND!r} (ChromaDB was removed in Phase 3; migrate with scripts/migrate_chroma_to_sqlite_vec.py)" >&2
  exit 1
fi

DB_DIR="${VECTOR_DB_PATH:-./private_data}"
echo "Setting up sqlite-vec Vector Database at ${DB_DIR}..."

mkdir -p "${DB_DIR}" uploads logs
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

echo "✓ Vector database setup complete"
