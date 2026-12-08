"""Small, provider-independent question/answer boundary for interactive planning."""
from __future__ import annotations

MAX_ROUNDS = 2
MAX_QUESTIONS = 3
MAX_QUESTION_CHARS = 300
MAX_ANSWER_CHARS = 1000


def _line(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit
            and bool(value.strip()) and value.isprintable())


def valid_answer(value):
    return _line(value, MAX_ANSWER_CHARS)


def valid_notice(value):
    if not isinstance(value, dict) or set(value) != {"reason", "next_action", "questions"}:
        return False
    if not _line(value["reason"], 4000) or not _line(value["next_action"], 4000):
        return False
    questions = value["questions"]
    return (isinstance(questions, list) and 1 <= len(questions) <= MAX_QUESTIONS
            and all(_line(q, MAX_QUESTION_CHARS) for q in questions)
            and len({q.strip().casefold() for q in questions}) == len(questions))


def validate_history(history):
    if not isinstance(history, list) or len(history) > MAX_ROUNDS:
        return False
    for round_ in history:
        if not isinstance(round_, list) or not 1 <= len(round_) <= MAX_QUESTIONS:
            return False
        for pair in round_:
            if (not isinstance(pair, dict) or set(pair) != {"question", "answer"}
                    or not _line(pair["question"], MAX_QUESTION_CHARS)
                    or not valid_answer(pair["answer"])):
                return False
        if len({pair["question"].strip().casefold() for pair in round_}) != len(round_):
            return False
    return True
