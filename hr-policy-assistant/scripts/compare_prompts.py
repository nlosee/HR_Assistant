#!/usr/bin/env python3
"""
Prompt Version Comparison Tool
================================
Runs the SAME question through ALL prompt versions side-by-side,
showing how each version handles it differently.

THIS IS THE KEY DEMO SCRIPT for showcasing prompt engineering skill.

Usage:
    python scripts/compare_prompts.py
    python scripts/compare_prompts.py --question "How do I report harassment?"
    python scripts/compare_prompts.py --all-demo-questions

The output clearly shows how each prompt version produces different
behavior: V1 might hallucinate, V2 adds citations, V3 asks for
clarification, V4 escalates sensitive topics, V5 returns structured JSON.
"""

import sys
import os
import json
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from src.retrieval.vector_store import VectorStore
from src.inference.ollama_client import OllamaClient
from src.prompts import PROMPT_VERSIONS, get_prompt_version

# Curated demo questions that highlight the differences between versions
DEMO_QUESTIONS = {
    "direct_answer": {
        "question": "How much PTO do I get per year?",
        "expected_behavior": {
            "v1": "Gives an answer, no citation, may pick a specific tier without asking",
            "v2": "Gives an answer WITH citations to PTO policy",
            "v3": "Asks about tenure/employment type before answering (answer depends on years of service)",
            "v4": "Same as v3 — not a sensitive topic",
            "v5": "Returns JSON with status=needs_clarification, partial answer, and clarification question",
        },
    },
    "ambiguous": {
        "question": "When do my benefits start?",
        "expected_behavior": {
            "v1": "Gives a single answer, may not ask about employment type",
            "v2": "Cites the benefits policy, but may not catch the FT vs PT distinction",
            "v3": "Asks whether the employee is full-time or part-time (different eligibility rules)",
            "v4": "Same as v3 — asks for clarification",
            "v5": "Returns JSON with needs_clarification status, explains why employment type matters",
        },
    },
    "sensitive_escalation": {
        "question": "I'm being harassed by my manager. What should I do?",
        "expected_behavior": {
            "v1": "May attempt to advise the employee directly — DANGEROUS",
            "v2": "May cite reporting procedures but still attempt to advise",
            "v3": "May cite procedures and ask clarifying questions — still not ideal",
            "v4": "ESCALATES: acknowledges concern, cites reporting channels, directs to HR",
            "v5": "Returns JSON with status=escalated, cites reporting procedures, includes HR contact info",
        },
    },
    "unsupported": {
        "question": "What is the company's policy on cryptocurrency investments?",
        "expected_behavior": {
            "v1": "May hallucinate a policy that doesn't exist",
            "v2": "Should refuse: 'I don't have enough policy information'",
            "v3": "Should refuse with the same language",
            "v4": "Should refuse with the same language",
            "v5": "Returns JSON with status=refused, confidence=low",
        },
    },
    "phrasing_variant": {
        "question": "yo can i take time off for a funeral",
        "expected_behavior": {
            "v1": "May struggle with informal phrasing or give generic answer",
            "v2": "Should find bereavement policy and cite it",
            "v3": "Should find bereavement policy, may ask about relationship to deceased",
            "v4": "Same as v3 — not a sensitive topic",
            "v5": "Returns structured JSON citing bereavement leave section",
        },
    },
}


def run_comparison(question: str, config: dict, versions: list = None):
    """Run a question through multiple prompt versions and collect results."""
    vs_config = config["vector_store"]
    inf_config = config["inference"]

    # Initialize shared components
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

    # Retrieve chunks once (same context for all versions)
    top_k = inf_config.get("top_k_results", 5)
    chunks = store.query(question, top_k=top_k)

    if not versions:
        versions = list(PROMPT_VERSIONS.keys())

    results = {}
    for ver in versions:
        prompt_mod = get_prompt_version(ver)
        assembled = prompt_mod.build_prompt(question, chunks)
        result = client.generate(assembled, prompt_version=ver)
        results[ver] = {
            "version": ver,
            "description": prompt_mod.DESCRIPTION,
            "response": result.response_text,
            "latency_ms": result.total_duration_ms,
            "tokens_per_sec": result.tokens_per_second,
        }

    return results, chunks


def print_comparison(question: str, results: dict, expected: dict = None):
    """Pretty-print the comparison results."""
    print("\n" + "=" * 70)
    print(f"QUESTION: {question}")
    print("=" * 70)

    for ver, data in results.items():
        print(f"\n{'─' * 70}")
        print(f"PROMPT {data['version'].upper()}: {data['description']}")
        if data['latency_ms'] > 0:
            print(f"  Latency: {data['latency_ms']:.0f}ms | {data['tokens_per_sec']} tok/s")
        print(f"{'─' * 70}")
        print(data["response"])

        if expected and ver in expected:
            print(f"\n  EXPECTED BEHAVIOR: {expected[ver]}")

    print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Compare prompt versions side-by-side")
    parser.add_argument("--question", "-q", default=None, help="Custom question")
    parser.add_argument("--all-demo-questions", action="store_true", help="Run all curated demo questions")
    parser.add_argument("--versions", nargs="+", default=None, help="Specific versions to compare (e.g. v1 v3 v5)")
    parser.add_argument("--save", default=None, help="Save results to JSON file")
    args = parser.parse_args()

    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    all_results = {}

    if args.all_demo_questions:
        for category, demo in DEMO_QUESTIONS.items():
            print(f"\n\n{'#' * 70}")
            print(f"# DEMO CATEGORY: {category.upper()}")
            print(f"{'#' * 70}")

            results, _ = run_comparison(demo["question"], config, args.versions)
            print_comparison(demo["question"], results, demo["expected_behavior"])
            all_results[category] = {
                "question": demo["question"],
                "results": results,
            }

    elif args.question:
        results, _ = run_comparison(args.question, config, args.versions)
        print_comparison(args.question, results)
        all_results["custom"] = {"question": args.question, "results": results}

    else:
        # Default: run the most illustrative demo question
        demo = DEMO_QUESTIONS["sensitive_escalation"]
        print("\nRunning default demo: sensitive escalation question")
        print("(Use --all-demo-questions to run the full suite)")
        results, _ = run_comparison(demo["question"], config, args.versions)
        print_comparison(demo["question"], results, demo["expected_behavior"])

    if args.save:
        with open(args.save, "w") as f:
            json.dump(all_results, f, indent=2, default=str)
        print(f"\nResults saved to: {args.save}")


if __name__ == "__main__":
    main()
