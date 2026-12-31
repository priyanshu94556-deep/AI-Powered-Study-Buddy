"""Flashcard generation and parsing."""

from dataclasses import dataclass
from typing import List

from study_buddy.ai_engine import ask_json


@dataclass
class Flashcard:
    number: int
    term: str
    definition: str


def generate_flashcards(source: str, num_cards: int = 8, from_notes: bool = False) -> List[Flashcard]:
    if from_notes:
        task = f'Create flashcards from these study notes:\n---\n{source}\n---'
    else:
        task = f'Create flashcards on the topic "{source}".'

    prompt = f"""{task}

Make exactly {num_cards} flashcards. Each card has a short term (a word, phrase
or question) and a clear definition in one or two sentences, written for a student.
Reply with ONLY valid JSON in exactly this shape, no extra text:
{{"flashcards": [{{"term": "...", "definition": "..."}}]}}"""

    try:
        data = ask_json(prompt)
    except ValueError:
        return _generate_flashcards_plain(source, num_cards, from_notes)
    cards = [
        Flashcard(
            number=i,
            term=str(item.get("term", "")).strip(),
            definition=str(item.get("definition", "")).strip(),
        )
        for i, item in enumerate(data.get("flashcards", []), start=1)
        if str(item.get("term", "")).strip()
    ]
    if not cards:
        return _generate_flashcards_plain(source, num_cards, from_notes)
    return cards


# ---------------------------------------------------------------------------
# Plain-text fallback, same idea as the quiz generator.
# ---------------------------------------------------------------------------
import re

from study_buddy.ai_engine import ask


def _parse_plain_flashcards(text: str) -> List[Flashcard]:
    cards: List[Flashcard] = []
    term = ""
    for line in text.splitlines():
        line = line.strip().strip("*#")
        if not line:
            continue
        term_match = re.match(r"^(?:TERM|Term)\s*[:\-]\s*(.+)$", line)
        def_match = re.match(r"^(?:DEFINITION|Definition)\s*[:\-]\s*(.+)$", line)
        pair = re.match(r"^(?:\d+[).]\s*)?(.{2,60}?)\s*(?:[:\-–—])\s+(.{10,})$", line)
        if term_match:
            term = term_match.group(1).strip()
        elif def_match and term:
            cards.append(
                Flashcard(number=len(cards) + 1, term=term, definition=def_match.group(1).strip())
            )
            term = ""
        elif pair and not term:
            cards.append(
                Flashcard(
                    number=len(cards) + 1,
                    term=pair.group(1).strip(),
                    definition=pair.group(2).strip(),
                )
            )
    return cards


def _generate_flashcards_plain(source: str, num_cards: int, from_notes: bool) -> List[Flashcard]:
    if from_notes:
        task = f"Create flashcards from these study notes:\n---\n{source}\n---"
    else:
        task = f'Create flashcards on the topic "{source}".'
    prompt = f"""{task}

Make exactly {num_cards} flashcards. Reply in EXACTLY this plain text format,
no JSON, no markdown, no extra text:

TERM: <short term>
DEFINITION: <definition in one or two sentences>"""
    cards = _parse_plain_flashcards(ask(prompt))
    if not cards:
        raise ValueError("No flashcards were generated. Please try again.")
    return cards
