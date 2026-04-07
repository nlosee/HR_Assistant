"""
Prompt Version Registry
========================
Central registry for all prompt versions. This makes it easy to:
  - Load any version by name
  - Compare versions side-by-side
  - Iterate through all versions for evaluation
"""

from src.prompts import v1_basic, v2_citations, v3_clarification, v4_escalation, v5_structured_output

PROMPT_VERSIONS = {
    "v1": v1_basic,
    "v2": v2_citations,
    "v3": v3_clarification,
    "v4": v4_escalation,
    "v5": v5_structured_output,
}


def get_prompt_version(version: str):
    """Get a prompt module by version string."""
    if version not in PROMPT_VERSIONS:
        available = ", ".join(PROMPT_VERSIONS.keys())
        raise ValueError(f"Unknown prompt version '{version}'. Available: {available}")
    return PROMPT_VERSIONS[version]


def list_versions() -> list:
    """Return all available prompt versions with descriptions."""
    return [
        {"version": mod.VERSION, "description": mod.DESCRIPTION}
        for mod in PROMPT_VERSIONS.values()
    ]
