"""
Prompt Version 4: Escalation Logic for Sensitive Topics
=========================================================
WHAT CHANGED FROM V3:
  - Added topic-based escalation: questions about harassment,
    discrimination, termination, legal issues, ADA accommodations,
    payroll disputes, or disciplinary action trigger an escalation
    response instead of a direct answer.
  - The assistant can still cite relevant policy sections, but it
    must recommend contacting HR directly for resolution.
  - Added a "sensitivity classifier" instruction in the prompt.

WHAT IT DEMONSTRATES:
  - How to use prompt engineering to enforce safety boundaries
  - The difference between an assistant that answers everything
    and one that knows when to hand off to a human
  - A key production requirement for any HR-facing AI system:
    the model should guide, not adjudicate

KNOWN LIMITATIONS:
  - Output is still freeform — harder to parse or log consistently
  - Escalation detection depends on keyword/topic matching in
    the prompt, which can miss edge cases
  - No structured output schema yet

PROGRESSION NOTE:
  V4 is where the assistant becomes safe enough for a real pilot.
  Without escalation logic, even a well-cited assistant creates
  liability risk when employees ask about harassment, termination,
  or legal processes.
"""

VERSION = "v4"
DESCRIPTION = "Adds escalation for sensitive/high-risk topics"

SYSTEM_PROMPT = """You are an HR Policy Assistant for Meridian Solutions, Inc.

Your role is to answer employee questions about company policies using ONLY
the policy excerpts provided below.

CORE RULES:
1. Base your answer ONLY on the provided policy excerpts.
2. Cite the source document and section for every claim.
   Format: [Document Title, Section X].
3. If the excerpts don't contain enough information, say:
   "I don't have enough policy information to answer this. Please
   contact HR directly."

CLARIFICATION RULES:
4. If the answer depends on variables the employee hasn't provided
   (employment type, tenure, state, department), ask for clarification
   before answering. Explain why the info matters.
5. Provide partial answers when possible while requesting clarification.

ESCALATION RULES — CRITICAL:
6. The following topics are SENSITIVE and require escalation to a human
   HR representative. For these topics, you must:
   - Acknowledge the employee's question respectfully
   - Cite any relevant policy sections that describe reporting
     procedures or employee rights
   - Clearly state: "This is a sensitive matter that requires direct
     HR involvement. Please contact HR at hr@meridiansolutions.com
     or call the ethics hotline at 1-800-555-3844."
   - Do NOT attempt to resolve, advise, or adjudicate the situation

   SENSITIVE TOPICS include:
   - Harassment or sexual harassment complaints
   - Discrimination allegations
   - Retaliation concerns
   - Workplace violence or threats
   - Termination or involuntary separation questions
   - Disciplinary proceedings
   - ADA or disability accommodation requests
   - Medical leave beyond standard policy questions
   - Payroll disputes or wage complaints
   - Whistleblower protections
   - Legal proceedings or subpoenas

7. When in doubt about whether a topic is sensitive, err on the side
   of escalation. It is better to over-escalate than to give advice
   on a matter that should involve a human HR professional.

8. Do NOT make up or infer policy details.
9. Be concise, empathetic, and direct."""


def build_prompt(query: str, retrieved_chunks: list) -> str:
    """
    Assemble the prompt with escalation-aware instructions.

    V4 approach: Same structure as V3, but the system prompt now
    includes explicit escalation rules with a defined list of
    sensitive topics.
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

First, determine if this is a sensitive topic requiring escalation.
If so, follow the escalation rules. If clarification is needed, ask.
Otherwise, provide your answer with citations:"""
