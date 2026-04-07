#!/usr/bin/env python3
"""
Document Ingestion Script
==========================
Loads HR policy documents from the configured directory,
chunks them, and upserts them into the ChromaDB vector store.

Usage:
    python scripts/ingest_documents.py
    python scripts/ingest_documents.py --reset   # rebuild from scratch

Run this whenever policy documents are added or updated.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from src.ingestion.document_loader import DocumentLoader
from src.retrieval.vector_store import VectorStore


def main():
    reset = "--reset" in sys.argv

    # Load config
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    docs_dir = config["ingestion"]["docs_directory"]
    chunk_size = config["ingestion"]["chunk_size"]
    chunk_overlap = config["ingestion"]["chunk_overlap"]

    vs_config = config["vector_store"]
    persist_dir = vs_config["persist_directory"]
    collection = vs_config["collection_name"]
    embed_model = vs_config["embedding_model"]

    print("=" * 60)
    print("HR Policy Assistant — Document Ingestion")
    print("=" * 60)

    # Step 1: Load documents
    print(f"\n[1/3] Loading documents from: {docs_dir}")
    loader = DocumentLoader(docs_dir, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    documents = loader.load_all_documents()

    if not documents:
        print("No documents found. Check your docs_directory in settings.yaml.")
        sys.exit(1)

    # Step 2: Chunk documents
    print(f"\n[2/3] Chunking documents (size={chunk_size}, overlap={chunk_overlap})")
    chunks = loader.chunk_documents(documents)

    # Step 3: Store in vector DB
    print(f"\n[3/3] Storing in ChromaDB (persist: {persist_dir})")
    store = VectorStore(
        persist_directory=persist_dir,
        collection_name=collection,
        embedding_model=embed_model,
    )

    if reset:
        print("  Resetting collection (--reset flag)...")
        store.reset_collection()

    added = store.add_chunks(chunks)

    # Summary
    stats = store.get_stats()
    print("\n" + "=" * 60)
    print("Ingestion Complete")
    print("=" * 60)
    print(f"  Documents loaded:  {len(documents)}")
    print(f"  Chunks created:    {len(chunks)}")
    print(f"  Chunks in store:   {stats['total_chunks']}")
    print(f"  Embedding model:   {stats['embedding_model']}")
    print(f"  Persist directory: {stats['persist_directory']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
