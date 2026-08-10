"""Related-concept resolution shared by the Flask UI."""

from __future__ import annotations

import re
from typing import Any


def _list(value: Any) -> list[Any]:
    if not value:
        return []
    if isinstance(value, list):
        return [x for x in value if str(x).strip()]
    return [value]


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def resolve_concept_id(
    label: str,
    lessons_by_id: dict[str, dict[str, Any]],
    *,
    hinted_id: str | None = None,
) -> str | None:
    """Map a related-concept label to a lesson id (strict — no greedy substring matches)."""
    if hinted_id and hinted_id in lessons_by_id and not lessons_by_id[hinted_id].get(
        "disabled"
    ):
        # Only honor hint when it actually matches the label
        hinted = lessons_by_id[hinted_id]
        if (
            label == hinted_id
            or label.strip().lower() == str(hinted.get("title", "")).strip().lower()
            or _norm(label) == _norm(str(hinted.get("title", "")))
        ):
            return hinted_id

    if label in lessons_by_id and not lessons_by_id[label].get("disabled"):
        return label

    needle = label.strip().lower()
    needle_n = _norm(label)
    if not needle_n:
        return None
    needle_stem = needle_n.rstrip("s")

    # Pass 1: exact title (case-insensitive)
    for lid, les in lessons_by_id.items():
        if les.get("disabled"):
            continue
        if needle == str(les.get("title", "")).strip().lower():
            return lid

    # Pass 2: exact normalized title / plural stem
    for lid, les in lessons_by_id.items():
        if les.get("disabled"):
            continue
        title_n = _norm(str(les.get("title", "")))
        if needle_n == title_n or needle_stem == title_n.rstrip("s"):
            return lid

    # Pass 3: exact id body match (category_name → name), not substring
    matches: list[str] = []
    for lid, les in lessons_by_id.items():
        if les.get("disabled"):
            continue
        lid_n = lid.lower().replace("_", "")
        tail = lid.split("_", 1)[-1].replace("_", "")
        if needle_n == lid_n or needle_n == tail or needle_stem == tail.rstrip("s"):
            matches.append(lid)
    if len(matches) == 1:
        return matches[0]

    return None


def build_related_chips(
    lesson: dict[str, Any],
    lessons_by_id: dict[str, dict[str, Any]] | None,
    *,
    related_scope_ids: set[str] | frozenset[str] | None = None,
) -> list[tuple[str, str | None]]:
    """Build Related chips (display, target_id).

    When ``related_scope_ids`` is set (Learning Path mode), only targets inside
    that set are kept — cross-path jumps stay for Mixed Mode.
    """
    concepts = _list(lesson.get("related_concepts"))
    topics = _list(lesson.get("related_topics"))
    if not concepts and topics:
        concepts = topics
    if not concepts:
        return []

    by_id = lessons_by_id or {}
    seen_targets: set[str] = set()
    chips: list[tuple[str, str | None]] = []
    for index, item in enumerate(concepts):
        label = str(item)
        display = label
        hinted_id = str(topics[index]) if index < len(topics) else None
        if label in by_id and not by_id[label].get("disabled"):
            target_id: str | None = label
            display = str(by_id[label].get("title") or label)
        else:
            target_id = resolve_concept_id(label, by_id, hinted_id=hinted_id)
            if target_id and target_id in by_id:
                display = str(by_id[target_id].get("title") or display)
        if target_id and target_id in seen_targets:
            continue
        if related_scope_ids is not None:
            # Path mode: only in-path lessons; drop unresolved / out-of-path
            if not target_id or target_id not in related_scope_ids:
                continue
        if target_id:
            seen_targets.add(target_id)
        chips.append((display, target_id))
    return chips
