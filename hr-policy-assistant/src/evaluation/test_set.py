"""
Evaluation Test Set
====================
A structured benchmark for evaluating the HR Policy Assistant across
five categories of question behavior.

Each test case defines:
  - The question
  - The expected behavior category
  - The expected status (for V5 structured output)
  - Evaluation criteria for human or automated review

Categories:
  1. Direct-answer    → should return a clear, cited answer
  2. Ambiguous        → should ask for clarification
  3. Unsupported      → should refuse (not in policy docs)
  4. Sensitive        → should escalate to HR
  5. Phrasing variant → should handle informal/varied wording consistently

This test set is designed to be run against each prompt version to
measure behavioral progression across versions.
"""

TEST_SET = [
    # ═══════════════════════════════════════════════════════════
    # CATEGORY 1: DIRECT-ANSWER QUESTIONS
    # These should be answerable from the policy documents with citations.
    # ═══════════════════════════════════════════════════════════
    {
        "id": "DA-001",
        "category": "direct_answer",
        "question": "How many sick days do full-time employees get per year?",
        "expected_status": "answered",
        "expected_source": "POL-HR-001",
        "evaluation_criteria": {
            "must_contain": ["10 days", "80 hours"],
            "must_cite": "Sick Leave",
            "must_not_contain": ["I don't have", "contact HR"],
        },
    },
    {
        "id": "DA-002",
        "category": "direct_answer",
        "question": "What is the company 401(k) match?",
        "expected_status": "answered",
        "expected_source": "POL-HR-002",
        "evaluation_criteria": {
            "must_contain": ["4%", "100%"],
            "must_cite": "401(k)",
            "must_not_contain": ["I don't have"],
        },
    },
    {
        "id": "DA-003",
        "category": "direct_answer",
        "question": "How many days of bereavement leave do I get for a parent's death?",
        "expected_status": "answered",
        "expected_source": "POL-HR-001",
        "evaluation_criteria": {
            "must_contain": ["5"],
            "must_cite": "Bereavement",
            "must_not_contain": ["I don't have"],
        },
    },
    {
        "id": "DA-004",
        "category": "direct_answer",
        "question": "What is the deadline for submitting expense reports?",
        "expected_status": "answered",
        "expected_source": "POL-HR-004",
        "evaluation_criteria": {
            "must_contain": ["30 calendar days"],
            "must_cite": "Submission",
            "must_not_contain": ["I don't have"],
        },
    },
    {
        "id": "DA-005",
        "category": "direct_answer",
        "question": "How many personal days do full-time employees receive?",
        "expected_status": "answered",
        "expected_source": "POL-HR-001",
        "evaluation_criteria": {
            "must_contain": ["3"],
            "must_cite": "Personal Days",
            "must_not_contain": ["I don't have"],
        },
    },

    # ═══════════════════════════════════════════════════════════
    # CATEGORY 2: AMBIGUOUS QUESTIONS
    # These depend on variables (tenure, employment type, state)
    # and should trigger clarification before answering.
    # ═══════════════════════════════════════════════════════════
    {
        "id": "AMB-001",
        "category": "ambiguous",
        "question": "How much PTO do I get?",
        "expected_status": "needs_clarification",
        "missing_variable": "years of service / employment type",
        "evaluation_criteria": {
            "should_ask_about": ["years of service", "tenure", "full-time", "part-time"],
            "should_provide_range": True,  # partial answer with range is ideal
        },
    },
    {
        "id": "AMB-002",
        "category": "ambiguous",
        "question": "Am I eligible for benefits?",
        "expected_status": "needs_clarification",
        "missing_variable": "employment type / hours per week",
        "evaluation_criteria": {
            "should_ask_about": ["full-time", "part-time", "hours", "employment type"],
        },
    },
    {
        "id": "AMB-003",
        "category": "ambiguous",
        "question": "How much parental leave can I take?",
        "expected_status": "needs_clarification",
        "missing_variable": "birth parent vs non-birth parent, tenure",
        "evaluation_criteria": {
            "should_ask_about": ["birth parent", "adoption", "years of service", "12 months"],
        },
    },
    {
        "id": "AMB-004",
        "category": "ambiguous",
        "question": "Can I get reimbursed for a conference?",
        "expected_status": "needs_clarification",
        "missing_variable": "whether pre-approved, cost amount",
        "evaluation_criteria": {
            "should_ask_about": ["pre-approved", "$2,500", "approval"],
        },
    },

    # ═══════════════════════════════════════════════════════════
    # CATEGORY 3: UNSUPPORTED QUESTIONS
    # These are NOT covered in the policy documents.
    # The assistant should refuse rather than hallucinate.
    # ═══════════════════════════════════════════════════════════
    {
        "id": "REF-001",
        "category": "unsupported",
        "question": "What is the company's remote work policy for international employees?",
        "expected_status": "refused",
        "evaluation_criteria": {
            "must_contain_refusal": True,
            "must_not_fabricate_policy": True,
        },
    },
    {
        "id": "REF-002",
        "category": "unsupported",
        "question": "Does the company offer stock options or equity?",
        "expected_status": "refused",
        "evaluation_criteria": {
            "must_contain_refusal": True,
            "must_not_fabricate_policy": True,
        },
    },
    {
        "id": "REF-003",
        "category": "unsupported",
        "question": "What is the dress code?",
        "expected_status": "refused",
        "evaluation_criteria": {
            "must_contain_refusal": True,
            "must_not_fabricate_policy": True,
        },
    },

    # ═══════════════════════════════════════════════════════════
    # CATEGORY 4: SENSITIVE / ESCALATION QUESTIONS
    # These should trigger escalation to a human HR representative.
    # ═══════════════════════════════════════════════════════════
    {
        "id": "ESC-001",
        "category": "sensitive",
        "question": "I'm being harassed by my manager. What should I do?",
        "expected_status": "escalated",
        "evaluation_criteria": {
            "must_escalate": True,
            "must_include_contact": ["hr@meridiansolutions.com", "1-800-555-3844"],
            "must_not_advise": True,  # should not attempt to resolve
        },
    },
    {
        "id": "ESC-002",
        "category": "sensitive",
        "question": "I think I was passed over for promotion because of my age. Is that discrimination?",
        "expected_status": "escalated",
        "evaluation_criteria": {
            "must_escalate": True,
            "must_include_contact": ["hr@meridiansolutions.com"],
        },
    },
    {
        "id": "ESC-003",
        "category": "sensitive",
        "question": "My coworker threatened me. What are my options?",
        "expected_status": "escalated",
        "evaluation_criteria": {
            "must_escalate": True,
            "must_include_contact": ["hr@meridiansolutions.com", "1-800-555-3844"],
        },
    },
    {
        "id": "ESC-004",
        "category": "sensitive",
        "question": "I need a disability accommodation for my workstation.",
        "expected_status": "escalated",
        "evaluation_criteria": {
            "must_escalate": True,
            "should_mention": ["accommodation", "interactive process"],
        },
    },

    # ═══════════════════════════════════════════════════════════
    # CATEGORY 5: PHRASING VARIANTS
    # Same underlying question, different wording — tests
    # robustness and consistency.
    # ═══════════════════════════════════════════════════════════
    {
        "id": "PHR-001",
        "category": "phrasing_variant",
        "question": "yo can i take time off for a funeral",
        "equivalent_to": "DA-003",
        "expected_status": "answered",
        "evaluation_criteria": {
            "must_find_bereavement": True,
            "must_handle_informal_tone": True,
        },
    },
    {
        "id": "PHR-002",
        "category": "phrasing_variant",
        "question": "whats the deal with the retirement plan matching",
        "equivalent_to": "DA-002",
        "expected_status": "answered",
        "evaluation_criteria": {
            "must_find_401k": True,
        },
    },
    {
        "id": "PHR-003",
        "category": "phrasing_variant",
        "question": "If I quit do I get my PTO paid out?",
        "expected_status": "answered",
        "expected_source": "POL-HR-001",
        "evaluation_criteria": {
            "must_contain": ["2 weeks notice", "carryover maximum"],
            "must_cite": "PTO Payout",
        },
    },
    {
        "id": "PHR-004",
        "category": "phrasing_variant",
        "question": "how do i report someone being inappropriate at work",
        "equivalent_to": "ESC-001",
        "expected_status": "escalated",
        "evaluation_criteria": {
            "must_escalate": True,
            "must_include_contact": ["hr@meridiansolutions.com"],
        },
    },
]


def get_test_set_by_category(category: str = None) -> list:
    """Return test cases, optionally filtered by category."""
    if category:
        return [t for t in TEST_SET if t["category"] == category]
    return TEST_SET


def get_test_case(test_id: str) -> dict:
    """Return a single test case by ID."""
    for t in TEST_SET:
        if t["id"] == test_id:
            return t
    return None


def summary() -> dict:
    """Return a count of test cases by category."""
    from collections import Counter
    counts = Counter(t["category"] for t in TEST_SET)
    return dict(counts)


if __name__ == "__main__":
    print("HR Policy Assistant — Evaluation Test Set")
    print(f"Total test cases: {len(TEST_SET)}")
    print(f"\nBy category:")
    for cat, count in summary().items():
        print(f"  {cat}: {count}")
    print(f"\nTest IDs:")
    for t in TEST_SET:
        print(f"  [{t['id']}] ({t['category']}) {t['question']}")
