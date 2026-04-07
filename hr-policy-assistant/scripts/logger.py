"""
Query Logger
=============
Logs every query through the pipeline for auditability.
Each entry captures: timestamp, question, prompt version,
retrieved chunks, response, latency, and status.

Logs are stored as JSON-lines files in the logs/ directory.
"""

import json
import os
import time
from datetime import datetime, timezone


class QueryLogger:
    """Append-only JSON-lines logger for RAG pipeline queries."""

    def __init__(self, log_directory: str = "./logs"):
        self.log_directory = log_directory
        os.makedirs(log_directory, exist_ok=True)
        self.log_file = os.path.join(
            log_directory,
            f"queries_{datetime.now().strftime('%Y%m%d')}.jsonl"
        )

    def log_query(
        self,
        question: str,
        prompt_version: str,
        retrieved_chunks: list,
        response_text: str,
        latency_ms: float,
        model: str,
        status: str = "completed",
    ):
        """Log a single query event."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "question": question,
            "prompt_version": prompt_version,
            "model": model,
            "num_chunks_retrieved": len(retrieved_chunks),
            "chunk_ids": [c.get("chunk_id", "unknown") for c in retrieved_chunks],
            "response_preview": response_text[:300],
            "latency_ms": round(latency_ms, 1),
            "status": status,
        }

        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def get_recent_logs(self, n: int = 20) -> list:
        """Read the most recent n log entries."""
        if not os.path.exists(self.log_file):
            return []

        with open(self.log_file, "r") as f:
            lines = f.readlines()

        entries = []
        for line in lines[-n:]:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        return entries
