#!/usr/bin/env python3
"""
Interactive Query Script
=========================
Ask questions against the HR policy assistant using any prompt version.

Usage:
    python scripts/query.py                    # uses default v5
    python scripts/query.py --version v1       # use a specific version
    python scripts/query.py --version v3 --question "How much PTO do I get?"

This is the main way to interact with the assistant during development
and demonstration.
"""

import sys
import os
import argparse
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from src.retrieval.vector_store import VectorStore
from src.inference.ollama_client import OllamaClient
from src.prompts import get_prompt_version, list_versions


def run_query(question: str, prompt_version: str, config: dict, verbose: bool = False):
    """Execute a single query through the full RAG pipeline."""

    vs_config = config["vector_store"]
    inf_config = config["inference"]

    # 1. Retrieve relevant chunks
    store = VectorStore(
        persist_directory=vs_config["persist_directory"],
        collection_name=vs_config["collection_name"],
        embedding_model=vs_config["embedding_model"],
    )

    top_k = inf_config.get("top_k_results", 5)
    results = store.query(question, top_k=top_k)

    if verbose:
        print(f"\n--- Retrieved {len(results)} chunks ---")
        for r in results:
            meta = r["metadata"]
            print(f"  [{r['distance']:.3f}] {meta['document_title']} > {meta['section_header']}")

    # 2. Build prompt using selected version
    prompt_mod = get_prompt_version(prompt_version)
    assembled_prompt = prompt_mod.build_prompt(question, results)

    if verbose:
        print(f"\n--- Prompt Version: {prompt_mod.VERSION} ---")
        print(f"  Description: {prompt_mod.DESCRIPTION}")
        print(f"  Prompt length: {len(assembled_prompt)} chars")

    # 3. Run inference
    client = OllamaClient(
        base_url=inf_config["ollama_base_url"],
        model=inf_config["model"],
        temperature=inf_config["temperature"],
        max_tokens=inf_config["max_tokens"],
    )

    result = client.generate(
        prompt=assembled_prompt,
        prompt_version=prompt_version,
    )

    return result, results


def main():
    parser = argparse.ArgumentParser(description="HR Policy Assistant — Query")
    parser.add_argument("--version", "-v", default="v5", help="Prompt version (v1-v5)")
    parser.add_argument("--question", "-q", default=None, help="Question to ask")
    parser.add_argument("--verbose", action="store_true", help="Show retrieval details")
    parser.add_argument("--list-versions", action="store_true", help="List all prompt versions")
    args = parser.parse_args()

    if args.list_versions:
        print("\nAvailable Prompt Versions:")
        for v in list_versions():
            print(f"  {v['version']}: {v['description']}")
        return

    # Load config
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    if args.question:
        # Single question mode
        result, chunks = run_query(args.question, args.version, config, args.verbose)

        print(f"\n{'=' * 60}")
        print(f"Prompt Version: {args.version}")
        print(f"Model: {result.model}")
        print(f"Latency: {result.total_duration_ms:.0f}ms | Tokens/sec: {result.tokens_per_second}")
        print(f"{'=' * 60}")
        print(f"\n{result.response_text}")
        print(f"\n{'=' * 60}")
    else:
        # Interactive mode
        print("\n" + "=" * 60)
        print(f"HR Policy Assistant (Prompt {args.version})")
        print("Type 'quit' to exit, 'switch vN' to change prompt version")
        print("=" * 60)

        current_version = args.version
        while True:
            try:
                question = input(f"\n[{current_version}] You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if not question:
                continue
            if question.lower() == "quit":
                break
            if question.lower().startswith("switch "):
                new_ver = question.split()[-1]
                try:
                    get_prompt_version(new_ver)
                    current_version = new_ver
                    print(f"Switched to prompt version {current_version}")
                except ValueError as e:
                    print(f"Error: {e}")
                continue

            result, _ = run_query(question, current_version, config, args.verbose)
            print(f"\nAssistant [{current_version}]: {result.response_text}")

            if result.total_duration_ms > 0:
                print(f"  ({result.total_duration_ms:.0f}ms, {result.tokens_per_second} tok/s)")


if __name__ == "__main__":
    main()
