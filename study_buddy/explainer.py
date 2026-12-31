"""Concept explainer."""

from study_buddy.ai_engine import ask


def explain_concept(topic: str, level: str = "high school") -> str:
    prompt = f"""Explain the concept "{topic}" for a {level} student.

Rules:
- Use plain, simple language suitable for that level.
- Start with a one-line simple definition.
- Then explain how it works in short paragraphs or bullet points.
- Give one everyday analogy or real-life example.
- End with a line starting with "In short:" that summarises it in one sentence.
- Do not use markdown code blocks."""
    return ask(prompt)
