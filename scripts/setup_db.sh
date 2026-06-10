#!/bin/bash

# Setup script for vector database

echo "Setting up Vector Database..."

# Create necessary directories
mkdir -p chroma_data
mkdir -p uploads
mkdir -p logs

echo "✓ Directories created"

# Initialize database (Python script)
python3 << 'EOF'
import chromadb
import os

db_path = './chroma_data'
os.makedirs(db_path, exist_ok=True)

try:
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_or_create_collection(
        name="documents",
        metadata={"hnsw:space": "cosine"}
    )
    print(f"✓ Vector database initialized at {db_path}")
except Exception as e:
    print(f"✗ Error initializing database: {e}")
EOF

echo "✓ Vector database setup complete"
