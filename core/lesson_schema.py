"""Mental-model lesson validation — understanding over completeness."""

from __future__ import annotations

import re
from typing import Any

BANNED_PHRASES = (
    "you already use",
    "this is important because",
    "this is important",
    "on your phone today",
    "your company vpn",
    "learn the definition",
    "connect it to a real example",
    "lorem ipsum",
    "todo",
    "tbd",
    "exists to solve a practical problem",
    "open chatgpt",
    "open any ai",
    "create an account",
    "use cursor",
    "company vpn",
)
# Note: real, verified commands (e.g. "npm install", "kubectl get pods") are
# allowed — they are not banned outright. Reviewers should still check that
# any command in a lesson is accurate, not hallucinated.

# Remember bullets should be concepts, not product demos / story examples
EXAMPLEISH = re.compile(
    r"^(a |an |the )?(chat assistant|coding tool|developer|team|user|phone|laptop|browser|"
    r"support bot|ci job|on-call|web app)\b|"
    r"\bfor example\b|"
    r"\bexplains dhcp\b|"
    r"\bsummarizes a failing\b",
    re.I,
)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return " ".join(_text(v) for v in value)
    if isinstance(value, dict):
        return " ".join(_text(v) for v in value.values())
    return str(value).strip()


def what_is_it(lesson: dict[str, Any]) -> str:
    return _text(lesson.get("what_is_it") or lesson.get("definition_en"))


def remember(lesson: dict[str, Any]) -> list[str]:
    value = lesson.get("remember") or []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    return []


def interview_question(lesson: dict[str, Any]) -> str:
    single = _text(lesson.get("interview_question"))
    if single:
        return single
    questions = lesson.get("interview_questions") or []
    if isinstance(questions, list) and questions:
        return _text(questions[0])
    return ""


def validate_lesson(lesson: dict[str, Any], *, strict: bool = True) -> list[str]:
    errors: list[str] = []
    if not isinstance(lesson, dict):
        return ["lesson must be an object"]
    if lesson.get("disabled"):
        return []
    if lesson.get("draft") and not strict:
        return []

    for field in ("id", "title", "category"):
        if not _text(lesson.get(field)):
            errors.append(f"missing {field}")

    wit = what_is_it(lesson)
    if not wit or len(wit) < 30:
        errors.append("missing/short what_is_it")
    elif len(wit) > 420:
        errors.append("what_is_it too long")

    points = remember(lesson)
    if len(points) < 2:
        errors.append("need at least 2 remember bullets")
    elif len(points) > 5:
        errors.append("too many remember bullets")
    else:
        for p in points:
            if EXAMPLEISH.search(p):
                errors.append("remember bullet looks like an example, not a concept")
                break

    iq = interview_question(lesson)
    if not iq:
        errors.append("missing interview_question")

    blob = " ".join(
        [wit, " ".join(points), _text(lesson.get("analogy")), iq]
    ).lower()
    for phrase in BANNED_PHRASES:
        if phrase in blob:
            errors.append(f"banned phrase: {phrase}")
            break

    return errors


def is_valid_lesson(lesson: dict[str, Any], *, strict: bool = True) -> bool:
    return not validate_lesson(lesson, strict=strict)
