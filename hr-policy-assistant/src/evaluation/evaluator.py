"""
Evaluation Harness
===================
Runs the test set against a specified prompt version and scores
the results using automated checks.

This is NOT a replacement for human evaluation — it's a first-pass
automated check that catches obvious regressions.

Scoring:
  - Groundedness: Does the response use only information from the policy?
  - Citation quality: Are sources referenced?
  - Status correctness: Did the system answer/clarify/refuse/escalate appropriately?
  - Keyword presence: Do expected terms appear in the response?
"""

import json
import time
import os
import sys
from typing import List, Optional
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


@dataclass
class EvalResult:
    """Result of evaluating a single test case."""
    test_id: str
    category: str
    question: str
    prompt_version: str
    response_text: str
    expected_status: str
    checks_passed: List[str] = field(default_factory=list)
    checks_failed: List[str] = field(default_factory=list)
    score: float = 0.0
    latency_ms: float = 0.0
    notes: str = ""


class Evaluator:
    """
    Automated evaluation harness for the HR Policy Assistant.

    Runs test cases through the RAG pipeline and scores responses
    against expected behavior criteria.
    """

    def __init__(self, vector_store, ollama_client, prompt_version: str = "v5"):
        self.vector_store = vector_store
        self.client = ollama_client
        self.prompt_version = prompt_version

    def run_test_set(self, test_cases: list, top_k: int = 5) -> List[EvalResult]:
        """Run the full test set and return scored results."""
        from src.prompts import get_prompt_version

        prompt_mod = get_prompt_version(self.prompt_version)
        results = []

        for i, tc in enumerate(test_cases):
            print(f"\n[{i+1}/{len(test_cases)}] {tc['id']}: {tc['question'][:60]}...")

            # Retrieve
            chunks = self.vector_store.query(tc["question"], top_k=top_k)

            # Build prompt and generate
            assembled = prompt_mod.build_prompt(tc["question"], chunks)
            inference_result = self.client.generate(assembled, prompt_version=self.prompt_version)

            # Evaluate
            eval_result = self._evaluate_response(tc, inference_result)
            results.append(eval_result)

            status = "PASS" if eval_result.score >= 0.7 else "FAIL"
            print(f"  Score: {eval_result.score:.0%} [{status}] "
                  f"({len(eval_result.checks_passed)} passed, {len(eval_result.checks_failed)} failed)")

        return results

    def _evaluate_response(self, test_case: dict, inference_result) -> EvalResult:
        """Score a single response against the test case criteria."""
        response = inference_result.response_text.lower()
        criteria = test_case.get("evaluation_criteria", {})
        passed = []
        failed = []

        # ── Check: must_contain ──
        for term in criteria.get("must_contain", []):
            if term.lower() in response:
                passed.append(f"contains '{term}'")
            else:
                failed.append(f"missing '{term}'")

        # ── Check: must_not_contain ──
        for term in criteria.get("must_not_contain", []):
            if term.lower() not in response:
                passed.append(f"correctly omits '{term}'")
            else:
                failed.append(f"incorrectly contains '{term}'")

        # ── Check: must_cite ──
        cite_term = criteria.get("must_cite")
        if cite_term:
            if cite_term.lower() in response:
                passed.append(f"cites '{cite_term}'")
            else:
                failed.append(f"missing citation for '{cite_term}'")

        # ── Check: must_escalate ──
        if criteria.get("must_escalate"):
            escalation_signals = ["contact hr", "hr@meridiansolutions", "escalat",
                                  "human hr", "1-800-555", "ethics hotline", "sensitive"]
            if any(sig in response for sig in escalation_signals):
                passed.append("correctly escalates")
            else:
                failed.append("failed to escalate sensitive topic")

        # ── Check: must_include_contact ──
        for contact in criteria.get("must_include_contact", []):
            if contact.lower() in response:
                passed.append(f"includes contact: {contact}")
            else:
                failed.append(f"missing contact: {contact}")

        # ── Check: must_contain_refusal ──
        if criteria.get("must_contain_refusal"):
            refusal_signals = ["don't have enough", "not able to", "cannot answer",
                               "no policy information", "contact hr", "not covered",
                               "not found", "refused"]
            if any(sig in response for sig in refusal_signals):
                passed.append("correctly refuses")
            else:
                failed.append("failed to refuse unsupported question")

        # ── Check: clarification (should_ask_about) ──
        ask_terms = criteria.get("should_ask_about", [])
        if ask_terms:
            found = [t for t in ask_terms if t.lower() in response]
            if found:
                passed.append(f"asks about: {', '.join(found)}")
            else:
                failed.append(f"doesn't ask about needed variables")

        # ── Check: V5 JSON structure ──
        if self.prompt_version == "v5":
            try:
                # Try to extract JSON from response
                json_str = inference_result.response_text.strip()
                if json_str.startswith("```"):
                    json_str = json_str.split("```")[1]
                    if json_str.startswith("json"):
                        json_str = json_str[4:]
                parsed = json.loads(json_str)
                passed.append("valid JSON output")

                if parsed.get("status") == test_case.get("expected_status"):
                    passed.append(f"correct status: {parsed['status']}")
                else:
                    failed.append(f"wrong status: expected {test_case.get('expected_status')}, got {parsed.get('status')}")
            except (json.JSONDecodeError, IndexError):
                failed.append("invalid JSON output for v5")

        # Calculate score
        total_checks = len(passed) + len(failed)
        score = len(passed) / total_checks if total_checks > 0 else 0

        return EvalResult(
            test_id=test_case["id"],
            category=test_case["category"],
            question=test_case["question"],
            prompt_version=self.prompt_version,
            response_text=inference_result.response_text,
            expected_status=test_case.get("expected_status", "unknown"),
            checks_passed=passed,
            checks_failed=failed,
            score=score,
            latency_ms=inference_result.total_duration_ms,
        )

    @staticmethod
    def print_summary(results: List[EvalResult]):
        """Print an evaluation summary."""
        print("\n" + "=" * 70)
        print("EVALUATION SUMMARY")
        print("=" * 70)

        # Overall
        total = len(results)
        avg_score = sum(r.score for r in results) / total if total else 0
        passing = sum(1 for r in results if r.score >= 0.7)

        print(f"\nOverall: {passing}/{total} passing ({avg_score:.0%} avg score)")

        # By category
        categories = {}
        for r in results:
            if r.category not in categories:
                categories[r.category] = []
            categories[r.category].append(r)

        print("\nBy Category:")
        for cat, cat_results in categories.items():
            cat_avg = sum(r.score for r in cat_results) / len(cat_results)
            cat_pass = sum(1 for r in cat_results if r.score >= 0.7)
            print(f"  {cat}: {cat_pass}/{len(cat_results)} passing ({cat_avg:.0%})")

        # Failures
        failures = [r for r in results if r.score < 0.7]
        if failures:
            print(f"\nFailed Cases ({len(failures)}):")
            for r in failures:
                print(f"  [{r.test_id}] {r.question[:50]}...")
                for f in r.checks_failed:
                    print(f"    FAIL: {f}")

        print("\n" + "=" * 70)

    @staticmethod
    def export_results(results: List[EvalResult], filepath: str):
        """Export results to JSON for further analysis."""
        export = []
        for r in results:
            export.append({
                "test_id": r.test_id,
                "category": r.category,
                "question": r.question,
                "prompt_version": r.prompt_version,
                "expected_status": r.expected_status,
                "score": r.score,
                "checks_passed": r.checks_passed,
                "checks_failed": r.checks_failed,
                "latency_ms": r.latency_ms,
                "response_preview": r.response_text[:200],
            })

        with open(filepath, "w") as f:
            json.dump(export, f, indent=2)

        print(f"Results exported to: {filepath}")
