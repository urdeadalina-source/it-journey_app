"""Choose today's lesson and the next suitable topic (Mixed / Learning Path)."""

from __future__ import annotations

from typing import Any, Literal

Mode = Literal["mixed", "path"]


def _prereqs_met(lesson: dict[str, Any], completed: set[str]) -> bool:
    return all(prereq in completed for prereq in lesson.get("prerequisites", []))


def _difficulty_ok(lesson: dict[str, Any], max_difficulty: int | None) -> bool:
    if max_difficulty is None:
        return True
    return int(lesson.get("difficulty", 1)) <= int(max_difficulty)


def select_next_in_path(
    path_topic_ids: list[str],
    lessons_by_id: dict[str, dict[str, Any]],
    completed_ids: set[str],
) -> dict[str, Any] | None:
    for topic_id in path_topic_ids:
        if topic_id in completed_ids:
            continue
        lesson = lessons_by_id.get(topic_id)
        if lesson is None or lesson.get("draft"):
            continue
        if _prereqs_met(lesson, completed_ids):
            return lesson
        # Path order wins: return first incomplete even if prereq missing
        return lesson
    return None


def select_next_mixed(
    lessons: list[dict[str, Any]],
    completed_ids: set[str],
    *,
    avoid_category: str | None = None,
    preferred_categories: list[str] | None = None,
    max_difficulty: int | None = None,
) -> dict[str, Any] | None:
    preferred = {c.lower() for c in (preferred_categories or [])}

    def eligible(lesson: dict[str, Any]) -> bool:
        if lesson.get("draft"):
            return False
        if lesson["id"] in completed_ids:
            return False
        if not _prereqs_met(lesson, completed_ids):
            return False
        if not _difficulty_ok(lesson, max_difficulty):
            return False
        if preferred and lesson.get("category", "").lower() not in preferred:
            return False
        return True

    candidates = [lesson for lesson in lessons if eligible(lesson)]
    if not candidates:
        return None

    def sort_key(lesson: dict[str, Any]) -> tuple:
        category_penalty = (
            1 if avoid_category and lesson.get("category") == avoid_category else 0
        )
        return (
            category_penalty,
            int(lesson.get("difficulty", 1)),
            lesson.get("category", ""),
            lesson.get("title", ""),
        )

    return sorted(candidates, key=sort_key)[0]


def select_next_lesson(
    lessons: list[dict[str, Any]],
    completed_ids: set[str],
    *,
    mode: Mode = "mixed",
    path_topic_ids: list[str] | None = None,
    lessons_by_id: dict[str, dict[str, Any]] | None = None,
    prefer_category: str | None = None,
    avoid_category: str | None = None,
    preferred_categories: list[str] | None = None,
    max_difficulty: int | None = None,
) -> dict[str, Any] | None:
    if mode == "path":
        by_id = lessons_by_id or {lesson["id"]: lesson for lesson in lessons}
        return select_next_in_path(path_topic_ids or [], by_id, completed_ids)

    preferred = list(preferred_categories or [])
    if prefer_category and prefer_category not in preferred:
        preferred = [prefer_category, *preferred]
    return select_next_mixed(
        lessons,
        completed_ids,
        avoid_category=avoid_category,
        preferred_categories=preferred or None,
        max_difficulty=max_difficulty,
    )


def select_todays_lesson(
    lessons: list[dict[str, Any]],
    completed_ids: set[str],
    *,
    in_progress_id: str | None = None,
    mode: Mode = "mixed",
    path_topic_ids: list[str] | None = None,
    lessons_by_id: dict[str, dict[str, Any]] | None = None,
    avoid_category: str | None = None,
    preferred_categories: list[str] | None = None,
    max_difficulty: int | None = None,
) -> dict[str, Any] | None:
    if in_progress_id:
        by_id = lessons_by_id or {lesson["id"]: lesson for lesson in lessons}
        lesson = by_id.get(in_progress_id)
        if lesson and lesson["id"] not in completed_ids:
            return lesson
    return select_next_lesson(
        lessons,
        completed_ids,
        mode=mode,
        path_topic_ids=path_topic_ids,
        lessons_by_id=lessons_by_id,
        avoid_category=avoid_category,
        preferred_categories=preferred_categories,
        max_difficulty=max_difficulty,
    )


def playlist_ids(
    lessons: list[dict[str, Any]],
    *,
    mode: Mode = "mixed",
    path_topic_ids: list[str] | None = None,
    lessons_by_id: dict[str, dict[str, Any]] | None = None,
    preferred_categories: list[str] | None = None,
    max_difficulty: int | None = None,
) -> list[str]:
    """Ordered topics you can step through with Previous / Next."""
    by_id = lessons_by_id or {lesson["id"]: lesson for lesson in lessons}
    if mode == "path":
        return [
            tid
            for tid in (path_topic_ids or [])
            if tid in by_id and not by_id[tid].get("draft") and not by_id[tid].get("disabled")
        ]

    preferred = {c.lower() for c in (preferred_categories or [])}

    def ok(lesson: dict[str, Any]) -> bool:
        if lesson.get("draft") or lesson.get("disabled"):
            return False
        if not _difficulty_ok(lesson, max_difficulty):
            return False
        if preferred and lesson.get("category", "").lower() not in preferred:
            return False
        return True

    ordered = sorted(
        (lesson for lesson in lessons if ok(lesson)),
        key=lambda les: (
            int(les.get("difficulty", 1)),
            str(les.get("category", "")),
            str(les.get("title", "")),
        ),
    )
    return [les["id"] for les in ordered]


def playlist_neighbors(
    playlist: list[str],
    current_id: str | None,
) -> tuple[str | None, str | None]:
    """Previous / next ids in a playlist (None at ends)."""
    if not playlist:
        return None, None
    if not current_id or current_id not in playlist:
        # No position yet — only "next" into the first item
        return None, playlist[0]
    idx = playlist.index(current_id)
    prev_id = playlist[idx - 1] if idx > 0 else None
    next_id = playlist[idx + 1] if idx + 1 < len(playlist) else None
    return prev_id, next_id
