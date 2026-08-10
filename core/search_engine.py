"""Simple full-text-ish search over lesson JSON fields."""

from __future__ import annotations

from typing import Any


def _haystack(lesson: dict[str, Any]) -> str:
    parts = [
        lesson.get("id", ""),
        lesson.get("title", ""),
        lesson.get("category", ""),
        lesson.get("definition_ro", ""),
        lesson.get("definition_en", ""),
        lesson.get("what_is_it", ""),
        " ".join(lesson.get("remember") or []),
        " ".join(lesson.get("related_concepts") or []),
        " ".join(lesson.get("related_topics") or []),
        str(lesson.get("interview_question", "")),
    ]
    return " ".join(parts).lower()


MAX_QUERY_CHARS = 100
MAX_QUERY_TOKENS = 12


def search_lessons(
    lessons: list[dict[str, Any]],
    query: str,
    *,
    limit: int = 20,
) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()[:MAX_QUERY_CHARS]
    if not q:
        return []
    tokens = [t for t in q.split() if t][:MAX_QUERY_TOKENS]
    scored: list[tuple[int, dict[str, Any]]] = []
    for lesson in lessons:
        text = _haystack(lesson)
        title = lesson.get("title", "").lower()
        score = 0
        if q in title:
            score += 50
        if q in lesson.get("id", "").lower():
            score += 40
        for token in tokens:
            if token in title:
                score += 10
            if token in text:
                score += 3
        if score:
            scored.append((score, lesson))
    scored.sort(key=lambda item: (-item[0], item[1].get("title", "")))
    return [lesson for _, lesson in scored[:limit]]
