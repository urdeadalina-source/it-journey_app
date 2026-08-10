"""Load lessons and learning paths."""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

from core.lesson_schema import validate_lesson

ROOT = Path(__file__).resolve().parent.parent
TOPICS_DIR = ROOT / "data" / "topics"
PATHS_FILE = ROOT / "data" / "learning_paths.json"


def _iter_lesson_files() -> list[Path]:
    if not TOPICS_DIR.exists():
        return []
    return sorted(TOPICS_DIR.rglob("*.json"))


def load_all_lessons(*, validate: bool = False) -> list[dict[str, Any]]:
    lessons: list[dict[str, Any]] = []
    for path in _iter_lesson_files():
        try:
            with path.open(encoding="utf-8") as f:
                lesson = json.load(f)
        except json.JSONDecodeError as exc:
            warnings.warn(
                f"Skipping invalid lesson JSON {path.relative_to(ROOT)}: {exc}",
                stacklevel=2,
            )
            continue
        if lesson.get("disabled"):
            continue
        lesson["_file_path"] = str(path.relative_to(ROOT))
        if validate and not lesson.get("draft"):
            errors = validate_lesson(lesson, strict=True)
            if errors:
                warnings.warn(
                    f"Skipping lesson {lesson.get('id') or path.name} "
                    f"— failed validation: {errors}",
                    stacklevel=2,
                )
                continue
        lessons.append(lesson)
    return lessons


def lessons_by_id() -> dict[str, dict[str, Any]]:
    return {lesson["id"]: lesson for lesson in load_all_lessons()}


def get_lesson(lesson_id: str) -> dict[str, Any] | None:
    return lessons_by_id().get(lesson_id)


def list_categories() -> list[str]:
    return sorted({lesson["category"] for lesson in load_all_lessons()})


def load_learning_paths() -> dict[str, dict[str, Any]]:
    if not PATHS_FILE.exists():
        return {}
    with PATHS_FILE.open(encoding="utf-8") as f:
        return json.load(f)
