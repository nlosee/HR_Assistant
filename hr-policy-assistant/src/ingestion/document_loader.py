"""
Document Loader & Chunker for HR Policy Assistant
===================================================
Reads policy documents from the local filesystem (or NAS mount),
parses metadata from frontmatter-style headers, and splits content
into overlapping chunks suitable for embedding and retrieval.

This module is intentionally simple — no cloud dependencies, no
external APIs. Everything runs against the local filesystem.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DocumentChunk:
    """A single retrievable chunk of a policy document."""
    chunk_id: str
    document_id: str
    document_title: str
    policy_owner: str
    effective_date: str
    section_header: str
    content: str
    chunk_index: int
    total_chunks: int
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_title": self.document_title,
            "policy_owner": self.policy_owner,
            "effective_date": self.effective_date,
            "section_header": self.section_header,
            "content": self.content,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
            **self.metadata,
        }


@dataclass
class ParsedDocument:
    """A fully parsed policy document with metadata and raw sections."""
    file_path: str
    document_id: str
    title: str
    policy_owner: str
    effective_date: str
    sections: List[dict]  # [{"header": str, "content": str}]
    raw_text: str


class DocumentLoader:
    """
    Loads and chunks HR policy documents from a directory.

    Designed for on-premise deployment where documents live on
    local storage or a NAS mount — no cloud storage SDKs needed.
    """

    def __init__(self, docs_directory: str, chunk_size: int = 500, chunk_overlap: int = 100):
        self.docs_directory = docs_directory
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def load_all_documents(self) -> List[ParsedDocument]:
        """Load and parse all supported documents from the configured directory."""
        documents = []
        if not os.path.isdir(self.docs_directory):
            raise FileNotFoundError(f"Documents directory not found: {self.docs_directory}")

        for filename in sorted(os.listdir(self.docs_directory)):
            if filename.endswith((".md", ".txt")):
                filepath = os.path.join(self.docs_directory, filename)
                doc = self._parse_document(filepath)
                if doc:
                    documents.append(doc)
                    print(f"  Loaded: {doc.title} ({len(doc.sections)} sections)")

        print(f"\nTotal documents loaded: {len(documents)}")
        return documents

    def chunk_documents(self, documents: List[ParsedDocument]) -> List[DocumentChunk]:
        """Split parsed documents into overlapping chunks for embedding."""
        all_chunks = []

        for doc in documents:
            doc_chunks = self._chunk_single_document(doc)
            all_chunks.extend(doc_chunks)

        print(f"Total chunks created: {len(all_chunks)}")
        return all_chunks

    def _parse_document(self, filepath: str) -> Optional[ParsedDocument]:
        """Parse a single document, extracting metadata and sections."""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                raw_text = f.read()
        except Exception as e:
            print(f"  Error reading {filepath}: {e}")
            return None

        # Extract metadata from document header
        document_id = self._extract_field(raw_text, r"\*\*Document ID:\*\*\s*(.+)")
        title = self._extract_field(raw_text, r"^#\s+(.+)", multiline=True)
        policy_owner = self._extract_field(raw_text, r"\*\*Policy Owner:\*\*\s*(.+)")
        effective_date = self._extract_field(raw_text, r"\*\*Effective Date:\*\*\s*(.+)")

        # Split into sections by ## headers
        sections = self._extract_sections(raw_text)

        return ParsedDocument(
            file_path=filepath,
            document_id=document_id or os.path.basename(filepath),
            title=title or os.path.basename(filepath),
            policy_owner=policy_owner or "Unknown",
            effective_date=effective_date or "Unknown",
            sections=sections,
            raw_text=raw_text,
        )

    def _extract_field(self, text: str, pattern: str, multiline: bool = False) -> Optional[str]:
        """Extract a single metadata field using a regex pattern."""
        flags = re.MULTILINE if multiline else 0
        match = re.search(pattern, text, flags)
        return match.group(1).strip() if match else None

    def _extract_sections(self, text: str) -> List[dict]:
        """Split document into sections based on markdown headers."""
        sections = []
        # Split on ## headers (level 2 and 3)
        parts = re.split(r"(^#{2,3}\s+.+$)", text, flags=re.MULTILINE)

        current_header = "Introduction"
        current_content = ""

        for part in parts:
            if re.match(r"^#{2,3}\s+", part):
                # Save previous section
                if current_content.strip():
                    sections.append({
                        "header": current_header,
                        "content": current_content.strip(),
                    })
                current_header = re.sub(r"^#{2,3}\s+", "", part).strip()
                current_content = ""
            else:
                current_content += part

        # Don't forget the last section
        if current_content.strip():
            sections.append({
                "header": current_header,
                "content": current_content.strip(),
            })

        return sections

    def _chunk_single_document(self, doc: ParsedDocument) -> List[DocumentChunk]:
        """Chunk a single document into overlapping pieces, preserving section context."""
        chunks = []
        chunk_index = 0

        for section in doc.sections:
            section_text = section["content"]
            # Split long sections into overlapping chunks
            text_chunks = self._split_text(section_text)

            for text_chunk in text_chunks:
                chunk_id = f"{doc.document_id}__chunk_{chunk_index:04d}"
                chunks.append(DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=doc.document_id,
                    document_title=doc.title,
                    policy_owner=doc.policy_owner,
                    effective_date=doc.effective_date,
                    section_header=section["header"],
                    content=text_chunk,
                    chunk_index=chunk_index,
                    total_chunks=0,  # filled in after
                ))
                chunk_index += 1

        # Backfill total_chunks
        for chunk in chunks:
            chunk.total_chunks = len(chunks)

        return chunks

    def _split_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks of approximately chunk_size characters."""
        if len(text) <= self.chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size

            # Try to break at a sentence or paragraph boundary
            if end < len(text):
                # Look for a good break point (period, newline) near the end
                breakpoint = text.rfind(". ", start + self.chunk_size // 2, end)
                if breakpoint == -1:
                    breakpoint = text.rfind("\n", start + self.chunk_size // 2, end)
                if breakpoint != -1:
                    end = breakpoint + 1

            chunks.append(text[start:end].strip())
            start = end - self.chunk_overlap

        return [c for c in chunks if c]  # filter empty


# ── Standalone usage ──
if __name__ == "__main__":
    import sys

    docs_dir = sys.argv[1] if len(sys.argv) > 1 else "./docs/policies"
    loader = DocumentLoader(docs_dir, chunk_size=500, chunk_overlap=100)

    print("Loading documents...")
    docs = loader.load_all_documents()

    print("\nChunking documents...")
    chunks = loader.chunk_documents(docs)

    print("\n--- Sample Chunks ---")
    for chunk in chunks[:3]:
        print(f"\n[{chunk.chunk_id}] Section: {chunk.section_header}")
        print(f"  {chunk.content[:120]}...")
