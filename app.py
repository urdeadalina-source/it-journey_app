"""Read-only Flask web application for IT Journey."""

from __future__ import annotations

import os
import secrets
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import Flask, abort, render_template, request, url_for

from core.lesson_selector import playlist_ids
from core.search_engine import search_lessons
from services.lesson_service import load_all_lessons, load_learning_paths
from ui.lesson_templates import build_related_chips

load_dotenv()

app = Flask(__name__)

FEEDBACK_EMAIL = os.environ.get("FEEDBACK_EMAIL", "").strip()


@app.context_processor
def _inject_feedback_email() -> dict:
    return {"feedback_email": FEEDBACK_EMAIL}


def _catalog() -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    lessons = [lesson for lesson in load_all_lessons() if not lesson.get("draft")]
    by_id = {lesson["id"]: lesson for lesson in lessons}
    return lessons, by_id, load_learning_paths()


def _safe_from(value: str | None) -> str | None:
    if not value or not value.startswith("/"):
        return None
    parsed = urlparse(value)
    return value if not parsed.netloc else None


def _playlist(
    lessons: list[dict], paths: dict[str, dict], mode: str, path_id: str | None, focus: str | None
) -> list[str]:
    if mode == "path":
        path = paths.get(path_id or "")
        if not path:
            return []
        return playlist_ids(lessons, mode="path", path_topic_ids=path.get("topic_ids", []))
    order = playlist_ids(lessons, mode="mixed")
    if focus in order:
        index = order.index(focus)
        return order[index:] + order[:index]
    return order


def _lesson_url(
    lesson_id: str, *, mode: str, path_id: str | None = None, focus: str | None = None, from_url: str | None = None
) -> str:
    params = {"mode": mode}
    if path_id:
        params["path"] = path_id
    if focus:
        params["focus"] = focus
    if from_url:
        params["from"] = from_url
    return url_for("lesson", lesson_id=lesson_id, **params)


@app.get("/")
def home():
    lessons, by_id, paths = _catalog()
    mode = request.args.get("mode", "mixed")
    if mode == "path":
        path_id = request.args.get("path")
        if path_id in paths:
            return path(path_id)
        mode = "mixed"
    focus = request.args.get("focus")
    order = _playlist(lessons, paths, mode, None, focus)
    if not order:
        abort(404)
    if focus not in by_id:
        focus = secrets.choice(order)
    return render_template(
        "home.html",
        lesson=by_id[focus],
        open_url=_lesson_url(focus, mode="mixed", focus=focus, from_url=request.full_path),
        paths=paths,
    )


@app.get("/path/<path_id>")
def path(path_id: str):
    lessons, by_id, paths = _catalog()
    selected_path = paths.get(path_id)
    if not selected_path:
        abort(404)
    order = _playlist(lessons, paths, "path", path_id, None)
    return render_template(
        "path.html",
        path=selected_path,
        path_id=path_id,
        paths=paths,
        lessons=[by_id[lesson_id] for lesson_id in order],
    )


@app.get("/lesson/<lesson_id>")
def lesson(lesson_id: str):
    lessons, by_id, paths = _catalog()
    lesson_data = by_id.get(lesson_id)
    if not lesson_data:
        abort(404)
    mode = request.args.get("mode", "mixed")
    path_id = request.args.get("path")
    focus = request.args.get("focus")
    if mode == "path" and path_id not in paths:
        mode, path_id = "mixed", None
    order = _playlist(lessons, paths, mode, path_id, focus)
    if lesson_id not in order:
        mode, path_id, focus = "mixed", None, lesson_id
        order = _playlist(lessons, paths, mode, path_id, focus)
    index = order.index(lesson_id)
    current_url = request.full_path.rstrip("?")
    from_url = _safe_from(request.args.get("from"))
    related_scope = set(order) if mode == "path" else None
    related = build_related_chips(lesson_data, by_id, related_scope_ids=related_scope)
    related = [
        (label, _lesson_url(topic_id, mode=mode, path_id=path_id, focus=focus, from_url=current_url))
        for label, topic_id in related
        if topic_id and topic_id != lesson_id
    ]
    return render_template(
        "lesson.html",
        lesson=lesson_data,
        mode=mode,
        previous_url=from_url,
        next_url=(
            _lesson_url(order[index + 1], mode=mode, path_id=path_id, focus=focus, from_url=current_url)
            if index + 1 < len(order)
            else None
        ),
        next_title=by_id[order[index + 1]]["title"] if index + 1 < len(order) else None,
        related=related,
        home_url=url_for("path", path_id=path_id) if mode == "path" else url_for("home", focus=focus),
    )


@app.get("/search")
def search():
    lessons, _, _ = _catalog()
    query = request.args.get("q", "").strip()
    results = search_lessons(lessons, query) if query else []
    source_url = request.full_path.rstrip("?")
    return render_template(
        "search.html",
        query=query,
        results=results,
        source_url=source_url,
    )


if __name__ == "__main__":
    app.run(debug=True)
