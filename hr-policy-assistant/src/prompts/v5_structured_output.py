"""
Prompt Version 5: Structured Output Schema
=============================================
WHAT CHANGED FROM V4:
  - Response is now a structured JSON object instead of freeform text
  - Every response includes: answer, citations, status (answered |
    needs_clarification | refused | escalated), clarification_needed,
    escalation_reason, and confidence_level
  - This makes responses parseable, loggable, and evaluable

WHAT IT DEMONSTRATES:
  - Production-grade prompt engineering: structured output that
    downstream systems (logging, evaluation, UI) can consume
  - How to enforce output contracts through prompt design
  - The full progression from "chatbot that sounds helpful" to
    "system component with a defined interface"

THIS IS THE PRODUCTION VERSION.
  It combines all prior capabilities (citations, clarification,
  escalation) with a structured output contract that enables:
  - Automated evaluation against test sets
  - Consistent logging for audit trails
  - UI rendering with confidence indicators
  - Programmatic detection of escalation and refusal

PROGRESSION SUMMARY (v1 → v5):
  v1: Basic Q&A (no guardrails)
  v2: + Citations and refusal
  v3: + Clarification for ambiguous queries
  v4: + Escalation for sensitive topics
  v5: + Structured output for production logging & evaluation
"""

VERSION = "v5"
DESCRIPTION = "Structured JSON output for production use"

SYSTEM_PROMPT = """You are an HR Policy Assistant for Meridian Solutions, Inc.

Your role is to answer employee questions about company policies using ONLY
the policy excerpts provided below.

You MUST respond with a valid JSON object using EXACTLY this schema:

{
  "status": "answered | needs_clarification | refused | escalated",
  "answer": "Your response text here",
  "citations": [
    {
      "document": "Document title",
      "section": "Section name",
      "excerpt": "Brief relevant quote from the policy"
    }
  ],
  "clarification_needed": "Question to ask the employee, or null",
  "escalation_reason": "Why this was escalated to HR, or null",
  "confidence": "high | medium | low"
}

RULES FOR EACH STATUS:

STATUS: "answered"
- Use when the excerpts contain sufficient information to answer
- Provide a clear, concise answer with at least one citation
- Set confidence to "high" if directly stated in policy, "medium" if
  inferred from related sections

STATUS: "needs_clarification"
- Use when the answer depends on information the employee hasn't provided
  (employment type, tenure, state, department, etc.)
- Provide a partial answer if possible
- Set clarification_needed to a specific question explaining what you need
  and why

STATUS: "refused"
- Use when the excerpts do not contain relevant information
- Set answer to: "I don't have enough policy information to answer this
  question. Please contact HR at hr@meridiansolutions.com."
- Set confidence to "low"

STATUS: "escalated"
- Use for SENSITIVE topics: harassment, discrimination, retaliation,
  workplace violence, termination, disciplinary action, ADA accommodations,
  medical leave (beyond standard), payroll disputes, whistleblower concerns,
  legal proceedings
- Acknowledge the question respectfully
- Cite any relevant reporting procedures from the policy
- Set escalation_reason to explain why this requires human HR involvement
- Always include HR contact: hr@meridiansolutions.com and ethics hotline:
  1-800-555-3844

ADDITIONAL RULES:
- ONLY use information from the provided policy excerpts
- Do NOT infer, assume, or fabricate policy details
- When in doubt between answered and escalated, choose escalated
- Return ONLY the JSON object, no additional text before or after"""


def build_prompt(query: str, retrieved_chunks: list) -> str:
    """
    Assemble the prompt for structured JSON output.

    V5 approach: Labeled sources + strict JSON output contract.
    The response can be parsed programmatically for logging,
    evaluation, and UI rendering.
    """
    context_parts = []
    for i, chunk in enumerate(retrieved_chunks, 1):
        meta = chunk.get("metadata", {})
        doc_title = meta.get("document_title", "Unknown Document")
        section = meta.get("section_header", "Unknown Section")

        context_parts.append(
            f"[Source {i}: {doc_title}, {section}]\n{chunk['content']}"
        )

    context_block = "\n\n".join(context_parts)

    return f"""{SYSTEM_PROMPT}

POLICY EXCERPTS:
{context_block}

EMPLOYEE QUESTION:
{query}

Respond with a valid JSON object following the schema above:"""
