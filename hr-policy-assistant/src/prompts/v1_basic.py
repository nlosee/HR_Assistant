"""
Prompt Version 1: Basic Question Answering
============================================
WHAT IT DOES:
  Answers questions using retrieved policy excerpts.
  Simple, direct — no citations, no refusal logic.

WHAT IT DEMONSTRATES:
  - Baseline RAG behavior
  - How a naive prompt generates plausible-sounding but
    unverifiable answers (no citations)
  - The starting point most teams begin with

KNOWN LIMITATIONS:
  - No citations → user cannot verify the answer
  - No refusal logic → model may hallucinate if context is insufficient
  - No clarification → ambiguous questions get a "best guess"
  - No escalation → sensitive topics handled the same as routine ones

PROGRESSION NOTE:
  This version exists to show what "minimum viable prompting" looks
  like — and why it's not enough for a production HR assistant.
"""

VERSION = "v1"
DESCRIPTION = "Basic question answering — no citations, no guardrails"

SYSTEM_PROMPT = """You are an HR Policy Assistant for Meridian Solutions, Inc.

Your job is to answer employee questions about company policies using the
policy excerpts provided below.

Answer the question based on the policy information given. Be helpful,
clear, and concise."""


def build_prompt(query: str, retrieved_chunks: list) -> str:
    """
    Assemble the prompt from query + retrieved context.

    V1 approach: Simple concatenation of context + question.
    No structured output, no citation requirements.
    """
    context_block = "\n\n".join(
        f"--- Policy Excerpt ---\n{chunk['content']}"
        for chunk in retrieved_chunks
    )

    return f"""{SYSTEM_PROMPT}

POLICY INFORMATION:
{context_block}

EMPLOYEE QUESTION:
{query}

ANSWER:"""
