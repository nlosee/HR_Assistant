#!/usr/bin/env python3
"""
Evaluation Runner
==================
Runs the evaluation test set against a specified prompt version
and prints a scored summary.

Usage:
    python scripts/run_eval.py                    # evaluate v5 (default)
    python scripts/run_eval.py --version v3       # evaluate a specific version
    python scripts/run_eval.py --version v1 --save results_v1.json
    python scripts/run_eval.py --category sensitive   # only sensitive questions
    python scripts/run_eval.py --compare v1 v3 v5    # compare multiple versions
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from src.retrieval.vector_store import VectorStore
from src.inference.ollama_client import OllamaClient
from src.evaluation.test_set import get_test_set_by_category, TEST_SET, summary
from src.evaluation.evaluator import Evaluator


def main():
    parser = argparse.ArgumentParser(description="HR Policy Assistant — Evaluation")
    parser.add_argument("--version", "-v", default="v5", help="Prompt version to evaluate")
    parser.add_argument("--category", "-c", default=None, help="Filter by category")
    parser.add_argument("--save", "-s", default=None, help="Save results to JSON")
    parser.add_argument("--compare", nargs="+", default=None, help="Compare multiple versions")
    args = parser.parse_args()

    # Load config
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    vs_config = config["vector_store"]
    inf_config = config["inference"]

    # Initialize components
    store = VectorStore(
        persist_directory=vs_config["persist_directory"],
        collection_name=vs_config["collection_name"],
        embedding_model=vs_config["embedding_model"],
    )

    client = OllamaClient(
        base_url=inf_config["ollama_base_url"],
        model=inf_config["model"],
        temperature=inf_config["temperature"],
        max_tokens=inf_config["max_tokens"],
    )

    # Get test cases
    test_cases = get_test_set_by_category(args.category)
    print(f"\nTest set: {len(test_cases)} cases")
    print(f"Categories: {summary()}")

    if args.compare:
        # Compare mode: run same test set through multiple versions
        print(f"\nComparing versions: {', '.join(args.compare)}")
        all_results = {}

        for ver in args.compare:
            print(f"\n{'=' * 60}")
            print(f"EVALUATING PROMPT VERSION: {ver}")
            print(f"{'=' * 60}")

            evaluator = Evaluator(store, client, prompt_version=ver)
            results = evaluator.run_test_set(test_cases)
            all_results[ver] = results

        # Print comparison summary
        print(f"\n\n{'=' * 70}")
        print("COMPARISON SUMMARY")
        print(f"{'=' * 70}")
        print(f"\n{'Version':<10} {'Passing':<12} {'Avg Score':<12} {'Avg Latency':<15}")
        print("-" * 50)
        for ver, results in all_results.items():
            total = len(results)
            passing = sum(1 for r in results if r.score >= 0.7)
            avg_score = sum(r.score for r in results) / total
            avg_latency = sum(r.latency_ms for r in results) / total
            print(f"{ver:<10} {passing}/{total:<9} {avg_score:<12.0%} {avg_latency:<15.0f}ms")

    else:
        # Single version evaluation
        print(f"\nEvaluating prompt version: {args.version}")
        evaluator = Evaluator(store, client, prompt_version=args.version)
        results = evaluator.run_test_set(test_cases)
        Evaluator.print_summary(results)

        if args.save:
            Evaluator.export_results(results, args.save)


if __name__ == "__main__":
    main()
