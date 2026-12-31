"""Quiz generation and parsing."""

from dataclasses import dataclass, field
from typing import List, Optional

from study_buddy.ai_engine import ask_json


@dataclass
class MCQOption:
    label: str
    text: str
    is_correct: bool = False


@dataclass
class QuizQuestion:
    number: int
    question: str
    correct_answer: str
    explanation: str = ""
    options: Optional[List[MCQOption]] = field(default=None)

    @property
    def is_mcq(self) -> bool:
        return bool(self.options)


def generate_quiz(topic: str, num_questions: int = 5, q_type: str = "mcq") -> List[QuizQuestion]:
    if q_type == "mcq":
        shape = (
            '{"questions": [{"question": "...", '
            '"options": [{"label": "A", "text": "..."}, {"label": "B", "text": "..."}, '
            '{"label": "C", "text": "..."}, {"label": "D", "text": "..."}], '
            '"correct_answer": "A", "explanation": "..."}]}'
        )
        rules = (
            "Each question must have exactly 4 options labelled A, B, C and D. "
            "correct_answer must be the label of the correct option. "
            "explanation must briefly say why that answer is correct, in one short sentence."
        )
    else:
        shape = (
            '{"questions": [{"question": "...", "correct_answer": "...", '
            '"explanation": "..."}]}'
        )
        rules = (
            "Each question is a short-answer question. correct_answer is the model "
            "answer in one or two sentences. explanation adds a helpful note."
        )

    prompt = f"""Create a quiz of {num_questions} questions on the topic "{topic}" for a student.

{rules}
Reply with ONLY valid JSON in exactly this shape, no extra text:
{shape}"""

    try:
        data = ask_json(prompt)
    except ValueError:
        return _generate_quiz_plain(topic, num_questions, q_type)
    questions: List[QuizQuestion] = []
    for i, item in enumerate(data.get("questions", []), start=1):
        correct = str(item.get("correct_answer", "")).strip()
        options = None
        if q_type == "mcq" and item.get("options"):
            options = [
                MCQOption(
                    label=str(opt.get("label", "")).strip().upper(),
                    text=str(opt.get("text", "")).strip(),
                    is_correct=str(opt.get("label", "")).strip().upper() == correct.upper(),
                )
                for opt in item["options"]
            ]
            correct = correct.upper()
        questions.append(
            QuizQuestion(
                number=i,
                question=str(item.get("question", "")).strip(),
                correct_answer=correct,
                explanation=str(item.get("explanation", "")).strip(),
                options=options,
            )
        )
    if not questions:
        return _generate_quiz_plain(topic, num_questions, q_type)
    return questions


# ---------------------------------------------------------------------------
# Plain-text fallback: if the AI will not return clean JSON, ask for a
# simple text format and parse that instead. The student never sees a
# format error just because the model answered in plain text.
# ---------------------------------------------------------------------------
import re

from study_buddy.ai_engine import ask


def _parse_plain_quiz(text: str, q_type: str) -> List[QuizQuestion]:
    blocks = re.split(r"\n\s*\n", text.strip())
    questions: List[QuizQuestion] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        question = ""
        options: List[MCQOption] = []
        answer = ""
        explanation = ""
        for line in lines:
            opt = re.match(r"^([A-D])[).]\s*(.+)$", line)
            if re.match(r"^(Q|Question)\s*\d*[.:)]?\s*", line, re.I) and not question:
                question = re.sub(r"^(Q|Question)\s*\d*[.:)]?\s*", "", line, flags=re.I)
            elif opt:
                options.append(MCQOption(label=opt.group(1), text=opt.group(2).strip()))
            elif re.match(r"^(Answer|Correct answer)\s*[:\-]", line, re.I):
                answer = re.sub(r"^(Answer|Correct answer)\s*[:\-]\s*", "", line, flags=re.I)
            elif re.match(r"^Explanation\s*[:\-]", line, re.I):
                explanation = re.sub(r"^Explanation\s*[:\-]\s*", "", line, flags=re.I)
            elif not question:
                question = line
            elif explanation:
                explanation += " " + line
        if not question or not answer:
            continue
        if q_type == "mcq":
            letter = answer.strip().upper()[:1]
            if letter not in "ABCD" or len(options) < 2:
                continue
            for opt in options:
                opt.is_correct = opt.label == letter
            questions.append(
                QuizQuestion(
                    number=len(questions) + 1,
                    question=question,
                    correct_answer=letter,
                    explanation=explanation,
                    options=options,
                )
            )
        else:
            questions.append(
                QuizQuestion(
                    number=len(questions) + 1,
                    question=question,
                    correct_answer=answer,
                    explanation=explanation,
                    options=None,
                )
            )
    return questions


def _generate_quiz_plain(topic: str, num_questions: int, q_type: str) -> List[QuizQuestion]:
    if q_type == "mcq":
        format_text = (
            "Q1. <question>\nA) <option>\nB) <option>\nC) <option>\nD) <option>\n"
            "Answer: <correct letter>\nExplanation: <one short sentence>"
        )
    else:
        format_text = (
            "Q1. <question>\nAnswer: <model answer in one or two sentences>\n"
            "Explanation: <one short sentence>"
        )
    prompt = f"""Create a quiz of {num_questions} questions on the topic "{topic}" for a student.

Reply in EXACTLY this plain text format, one blank line between questions,
no JSON, no markdown, no extra text:

{format_text}"""
    questions = _parse_plain_quiz(ask(prompt), q_type)
    if not questions:
        raise ValueError("No quiz questions were generated. Please try again.")
    return questions
