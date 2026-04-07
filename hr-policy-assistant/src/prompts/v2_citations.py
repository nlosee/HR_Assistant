"""
Prompt Version 2: Citations and Source Attribution
====================================================
WHAT CHANGED FROM V1:
  - Added requirement to cite the specific policy document and section
  - Added explicit instruction to quote or paraphrase from the evidence
  - Added basic refusal: "If the answer is not in the provided excerpts,
    say so rather than guessing."

WHAT IT DEMONSTRATES:
  - How adding citation requirements dramatically improves verifiability
  - How a simple refusal instruction reduces hallucination
  - The difference between "sounds right" and "is grounded"

KNOWN LIMITATIONS:
  - Refusal language is still vague — the model may still hedge
  - No clarification behavior for ambiguous questions
  - No escalation for sensitive topics
  - Output format is freeform, hard to parse programmatically

PROGRESSION NOTE:
  V2 is the first version an organization could realistically trust
  for low-stakes policy questions. But it still can't handle the
  gray areas that make HR interesting.
"""

VERSION = "v2"
DESCRIPTION = "Adds citation requirements and basic refusal"

SYSTEM_PROMPT = """You are an HR Policy Assistant for Meridian Solutions, Inc.

Your role is to answer employee questions about company policies using ONLY
the policy excerpts provided below.

RULES:
1. Base your answer ONLY on the provided policy excerpts.
2. For every claim in your answer, cite the source document and section.
   Format citations as: [Document Title, Section X].
3. If the provided excerpts do not contain enough information to answer
   the question, say: "I don't have enough policy information to answer
   this question. Please contact HR directly."
4. Do NOT make up or infer policy details that are not explicitly stated
   in the excerpts.
5. Be concise and direct."""


def build_prompt(query: str, retrieved_chunks: list) -> str:
    """
    Assemble the prompt with citation-aware context formatting.

    V2 approach: Each excerpt is labeled with its source document
    and section so the model can reference them in citations.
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

Provide your answer with citations to the source documents and sections:"""
