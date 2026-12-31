"""Notes summarizer."""

from study_buddy.ai_engine import ask

_STYLE_INSTRUCTIONS = {
    "bullet": "Summarise as clear bullet points of the key facts, one fact per bullet.",
    "paragraph": "Summarise as one or two short, easy-to-read paragraphs.",
    "outline": (
        "Summarise as a structured outline with main headings and "
        "indented sub-points under each heading."
    ),
}


def summarize_notes(notes: str, style: str = "bullet") -> str:
    instruction = _STYLE_INSTRUCTIONS.get(style, _STYLE_INSTRUCTIONS["bullet"])
    prompt = f"""Summarise the study notes below for a student revising for an exam.

{instruction}
Keep every important fact, date, name and definition. Remove repetition.
Do not add information that is not in the notes.
Do not use markdown code blocks.

Notes:
---
{notes}
---"""
    return ask(prompt)
