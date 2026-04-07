"""
Vector Store Module — ChromaDB Integration
============================================
Handles embedding generation and vector storage using ChromaDB
with a locally-running sentence-transformer model.

Key design decisions:
  - Embeddings are generated locally (no API calls to OpenAI/etc.)
  - ChromaDB persists to local disk (NAS-friendly)
  - Metadata is stored alongside vectors for filtered retrieval
  - The collection can be rebuilt from source documents at any time
"""

import os
from typing import List, Optional

import chromadb
from chromadb.config import Settings

# Lazy import — only needed during ingestion, not query time if
# the collection already has embeddings stored.
_embedding_model = None


def _get_embedding_function(model_name: str = "all-MiniLM-L6-v2"):
    """
    Returns a ChromaDB-compatible embedding function using
    sentence-transformers. Runs entirely on-device.
    """
    from chromadb.utils import embedding_functions
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=model_name
    )


class VectorStore:
    """
    Manages the ChromaDB collection for HR policy chunks.

    Designed for on-premise / NAS deployment:
      - Persists to a local directory
      - Uses a local embedding model (no cloud calls)
      - Supports full rebuild from source documents
    """

    def __init__(
        self,
        persist_directory: str = "./data/chromadb",
        collection_name: str = "hr_policies",
        embedding_model: str = "all-MiniLM-L6-v2",
    ):
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_model = embedding_model

        # Ensure storage directory exists
        os.makedirs(persist_directory, exist_ok=True)

        # Initialize ChromaDB with persistent storage
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )

        # Get or create the collection with our embedding function
        self.embedding_fn = _get_embedding_function(embedding_model)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_fn,
            metadata={"description": "HR policy document chunks"},
        )

        print(f"Vector store initialized: {self.collection.count()} chunks in collection")

    def add_chunks(self, chunks: list, batch_size: int = 50) -> int:
        """
        Add document chunks to the vector store.

        Args:
            chunks: List of DocumentChunk objects (from document_loader.py)
            batch_size: Number of chunks to upsert per batch

        Returns:
            Number of chunks added
        """
        if not chunks:
            print("No chunks to add.")
            return 0

        ids = []
        documents = []
        metadatas = []

        for chunk in chunks:
            # Build the text that will be embedded
            # Prepend section header for better semantic matching
            embed_text = f"[{chunk.section_header}] {chunk.content}"

            ids.append(chunk.chunk_id)
            documents.append(embed_text)
            metadatas.append({
                "document_id": chunk.document_id,
                "document_title": chunk.document_title,
                "policy_owner": chunk.policy_owner,
                "effective_date": chunk.effective_date,
                "section_header": chunk.section_header,
                "chunk_index": chunk.chunk_index,
                "total_chunks": chunk.total_chunks,
            })

        # Upsert in batches
        total_added = 0
        for i in range(0, len(ids), batch_size):
            batch_ids = ids[i:i + batch_size]
            batch_docs = documents[i:i + batch_size]
            batch_meta = metadatas[i:i + batch_size]

            self.collection.upsert(
                ids=batch_ids,
                documents=batch_docs,
                metadatas=batch_meta,
            )
            total_added += len(batch_ids)
            print(f"  Upserted batch: {total_added}/{len(ids)} chunks")

        print(f"Vector store now contains {self.collection.count()} chunks")
        return total_added

    def query(
        self,
        query_text: str,
        top_k: int = 5,
        filter_document_id: Optional[str] = None,
    ) -> List[dict]:
        """
        Retrieve the most relevant chunks for a query.

        Args:
            query_text: The user's question
            top_k: Number of results to return
            filter_document_id: Optional filter to search within a specific document

        Returns:
            List of result dicts with keys: chunk_id, content, metadata, distance
        """
        where_filter = None
        if filter_document_id:
            where_filter = {"document_id": filter_document_id}

        results = self.collection.query(
            query_texts=[query_text],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        # Flatten the nested result structure
        formatted = []
        if results and results["ids"] and results["ids"][0]:
            for i, chunk_id in enumerate(results["ids"][0]):
                formatted.append({
                    "chunk_id": chunk_id,
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                })

        return formatted

    def reset_collection(self):
        """Delete and recreate the collection. Use during re-ingestion."""
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_fn,
            metadata={"description": "HR policy document chunks"},
        )
        print(f"Collection '{self.collection_name}' reset. Count: {self.collection.count()}")

    def get_stats(self) -> dict:
        """Return basic stats about the vector store."""
        count = self.collection.count()
        return {
            "collection_name": self.collection_name,
            "total_chunks": count,
            "persist_directory": self.persist_directory,
            "embedding_model": self.embedding_model,
        }


# ── Standalone usage ──
if __name__ == "__main__":
    store = VectorStore()
    print("\nStore stats:", store.get_stats())

    # Quick test query
    results = store.query("How much PTO do I get?", top_k=3)
    print(f"\nQuery results ({len(results)} hits):")
    for r in results:
        print(f"  [{r['distance']:.3f}] {r['metadata']['section_header']}: {r['content'][:80]}...")
