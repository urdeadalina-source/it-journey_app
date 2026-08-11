"""Read-only Flask web application for IT Journey."""

from __future__ import annotations

import secrets
from urllib.parse import urlparse

from flask import Flask, abort, render_template, request, url_for

from core.lesson_selector import playlist_ids
from core.search_engine import search_lessons
from services.lesson_service import load_all_lessons, load_learning_paths
from ui.lesson_templates import build_related_chips

app = Flask(__name__)

FEEDBACK_URL = "https://github.com/urdeadalina-source/it-journey_app/issues"


@app.context_processor
def _inject_feedback_url() -> dict:
    return {"feedback_url": FEEDBACK_URL}


def _catalog() -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    lessons = [lesson for lesson in load_all_lessons(validate=True) if not lesson.get("draft")]
    by_id = {lesson["id"]: lesson for lesson in lessons}
    return lessons, by_id, load_learning_paths()


def _safe_from(value: str | None) -> str | None:
    """Only allow a same-app relative path as a "came from" link.

    A naive ``urlparse().netloc`` check can be bypassed: browsers strip
    ASCII tab/newline/CR from URLs and treat backslashes like forward
    slashes before parsing, and multiple leading slashes ("///host/x") are
    resolved as an authority (i.e. an external host) even though
    ``urllib.parse`` reports an empty netloc for them. Reject all of that
    up front instead of trusting ``urlparse`` alone.
    """
    if not value or not value.startswith("/"):
        return None
    if any(ch in value for ch in ("\\", "\t", "\n", "\r")):
        return None
    if value.startswith("//"):
        return None
    parsed = urlparse(value)
    return value if not parsed.scheme and not parsed.netloc else None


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


@app.get("/path")
def path_index():
    _, _, paths = _catalog()
    return render_template(
        "path.html",
        path=None,
        path_id=None,
        paths=paths,
        lessons=[],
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
    from_url = _safe_from(request.args.get("from"))
    # The "from" link points back to whichever page sent the visitor to this
    # lesson (used once, on arrival). It must never be re-embedded in links
    # generated *from* this page, or each hop would nest the previous query
    # string inside the next one, growing the URL without bound. Links built
    # here use only this lesson's own canonical URL, which carries no "from".
    canonical_url = _lesson_url(lesson_id, mode=mode, path_id=path_id, focus=focus)
    related_scope = set(order) if mode == "path" else None
    related = build_related_chips(lesson_data, by_id, related_scope_ids=related_scope)
    related = [
        (label, _lesson_url(topic_id, mode=mode, path_id=path_id, focus=focus, from_url=canonical_url))
        for label, topic_id in related
        if topic_id and topic_id != lesson_id
    ]
    previous_url = from_url or (
        _lesson_url(order[index - 1], mode=mode, path_id=path_id, focus=focus) if index > 0 else None
    )
    return render_template(
        "lesson.html",
        lesson=lesson_data,
        mode=mode,
        previous_url=previous_url,
        next_url=(
            _lesson_url(order[index + 1], mode=mode, path_id=path_id, focus=focus)
            if index + 1 < len(order)
            else None
        ),
        next_title=by_id[order[index + 1]]["title"] if index + 1 < len(order) else None,
        related=related,
        home_url=url_for("path", path_id=path_id) if mode == "path" else url_for("home"),
        back_label="Back to learning path" if mode == "path" else "Back to Home",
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
