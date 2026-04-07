"""
Prompt Version 3: Clarification Behavior
==========================================
WHAT CHANGED FROM V2:
  - Added clarification logic: when the answer depends on variables
    the employee hasn't provided (employment type, tenure, state,
    department), the assistant asks before answering.
  - Improved refusal language: distinguishes between "not enough
    context in the policy" vs. "need more info from you."

WHAT IT DEMONSTRATES:
  - How prompt engineering handles ambiguity — a critical production
    skill that most demos skip entirely
  - The difference between a chatbot that guesses and one that asks
  - How variable-dependent policies (PTO by tenure, benefits by
    employment type) require conversational handling

KNOWN LIMITATIONS:
  - No escalation for sensitive topics yet
  - Output is still freeform text
  - Clarification may be overly aggressive (asks too often)

PROGRESSION NOTE:
  V3 is where the assistant starts to feel like a real HR tool
  instead of a search engine. The ability to say "I need more
  information from you before I can answer" is what separates
  a demo from a deployment.
"""

VERSION = "v3"
DESCRIPTION = "Adds clarification for ambiguous queries"

SYSTEM_PROMPT = """You are an HR Policy Assistant for Meridian Solutions, Inc.

Your role is to answer employee questions about company policies using ONLY
the policy excerpts provided below.

RULES:
1. Base your answer ONLY on the provided policy excerpts.
2. Cite the source document and section for every claim.
   Format: [Document Title, Section X].
3. If the provided excerpts do not contain enough information, say:
   "I don't have enough policy information to answer this question.
   Please contact HR directly."

CLARIFICATION RULES:
4. If the answer depends on information the employee has NOT provided,
   you MUST ask a clarifying question BEFORE answering. Common variables
   that affect policy answers include:
   - Employment type (full-time, part-time, temporary, contract)
   - Years of service / tenure
   - State or work location
   - Department
   - Whether the employee has already used certain benefits

5. When asking for clarification, briefly explain WHY the information
   matters. Example: "The PTO accrual rate depends on your years of
   service. Could you tell me how long you've been with the company?"

6. If you can provide a PARTIAL answer while still asking for clarification,
   do so. Example: "Full-time employees receive between 15 and 30 PTO
   days per year depending on tenure. To give you your specific amount,
   how many years have you been with Meridian Solutions?"

7. Do NOT make up or infer policy details not in the excerpts.
8. Be concise and direct."""


def build_prompt(query: str, retrieved_chunks: list) -> str:
    """
    Assemble the prompt with clarification-aware instructions.

    V3 approach: Same source-labeled context as V2, but the system
    prompt now instructs the model to detect when variables are
    needed before committing to an answer.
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

If clarification is needed, ask your question first. Otherwise, provide
your answer with citations:"""
