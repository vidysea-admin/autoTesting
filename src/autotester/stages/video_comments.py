"""Timestamped comments on a video, and promoting one to a pointer (TP2, TP6).

One job: validate and store a comment (second, text, author from the session), and turn a
comment into a pointer line the review's own parser (`stages/video_pointers.py`) accepts. The
text is stored exactly as given and is escaped wherever it is shown (the views do that). A
promoted comment keeps its row; promoting again changes nothing.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from datetime import UTC, datetime

from autotester.auth import db
from autotester.auth.store import auth_store, on_mongo, video_tx
from autotester.schema.video_share import (
    MAX_COMMENT_CHARS,
    MIN_COMMENT_CHARS,
    VideoComment,
    comment_pin,
)
from autotester.stages.video_access import clean_email
from autotester.stages.video_pointers import MAX_POINTER_NOTE_CHARS, parse_pointers


class CommentError(ValueError):
    """The comment was refused; the message is the sentence the page shows."""


def _now() -> str:
    return datetime.now(UTC).isoformat()


def parse_at_s(raw: object, duration_s: float | None) -> float:
    """The second a comment is pinned to: a finite number in [0, duration]. Without a known
    duration only the lower bound and finiteness apply."""
    try:
        if isinstance(raw, bool):
            raise TypeError
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        raise CommentError("the time must be a number of seconds") from None
    if not math.isfinite(value) or value < 0:
        raise CommentError("the time must be zero or more seconds")
    if duration_s is not None and value > duration_s:
        raise CommentError(f"the time is past the end of the video ({duration_s:g} seconds)")
    return value


def clean_text(raw: object) -> str:
    text = str(raw or "").strip()
    lo, hi = MIN_COMMENT_CHARS, MAX_COMMENT_CHARS
    if not lo <= len(text) <= hi:
        raise CommentError(f"a comment is {lo} to {hi} characters")
    return text


def _row(row: Mapping[str, object]) -> VideoComment:
    fields = VideoComment.model_fields.keys() & row.keys()
    return VideoComment.model_validate({name: row[name] for name in fields})


def add_comment(slug: str, video_id: str, author: str, at_s: float, text: str,
                pin_x: float | str | None = None, pin_y: float | str | None = None) -> VideoComment:
    try:
        x, y = comment_pin(float(pin_x) if isinstance(pin_x, str) else pin_x,
                           float(pin_y) if isinstance(pin_y, str) else pin_y)
    except (ValueError, OverflowError):
        raise CommentError("a pin needs two coordinates between 0 and 1") from None
    if on_mongo():
        with video_tx(True) as tx:
            saved = tx.add_comment(slug, video_id, clean_email(author), at_s, text, _now(), x, y)
            return _row(saved)
    with db.transaction() as conn:
        new_id = conn.execute(
            "INSERT INTO video_comments (slug, video_id, author, at_s, text, created_at, "
            "pin_x, pin_y) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (slug, video_id, clean_email(author), at_s, text, _now(), x, y)).lastrowid
        row = conn.execute("SELECT * FROM video_comments WHERE id = ?", (new_id,)).fetchone()
    return _row(row)


def list_comments(slug: str, video_id: str) -> list[VideoComment]:
    """Oldest second first, then oldest comment first."""
    if not auth_store().exists():
        return []
    if on_mongo():
        with video_tx() as tx:
            return [_row(r) for r in tx.comment_rows(slug, video_id)]
    with db.reading() as conn:
        return [_row(r) for r in conn.execute(
            "SELECT * FROM video_comments WHERE slug = ? AND video_id = ? ORDER BY at_s, id",
            (slug, video_id))]


def get_comment(slug: str, video_id: str, comment_id: int) -> VideoComment | None:
    """A comment of THIS video only: an id from another video is not found."""
    if not auth_store().exists():
        return None
    if on_mongo():
        with video_tx() as tx:
            found = tx.comment_row(comment_id)
        mine = found is not None and (found["slug"], found["video_id"]) == (slug, video_id)
        return _row(found) if mine and found is not None else None
    with db.reading() as conn:
        row = conn.execute("SELECT * FROM video_comments WHERE id = ? AND slug = ? AND "
                           "video_id = ?", (comment_id, slug, video_id)).fetchone()
    return None if row is None else _row(row)


def edit_comment(comment_id: int, text: str) -> VideoComment | None:
    """Replace the text and stamp `edited_at` (the marker the page shows)."""
    if on_mongo():
        with video_tx(True) as tx:
            edited = tx.edit_comment(comment_id, text, _now())
        return None if edited is None else _row(edited)
    with db.transaction() as conn:
        conn.execute("UPDATE video_comments SET text = ?, edited_at = ? WHERE id = ?",
                     (text, _now(), comment_id))
        row = conn.execute("SELECT * FROM video_comments WHERE id = ?", (comment_id,)).fetchone()
    return None if row is None else _row(row)


def delete_comment(comment_id: int) -> None:
    if on_mongo():
        with video_tx(True) as tx:
            tx.delete_comment(comment_id)
        return
    with db.transaction() as conn:
        conn.execute("DELETE FROM video_comments WHERE id = ?", (comment_id,))


def _clock(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def pointer_line(at_s: float, text: str, duration_s: float | None) -> str:
    """The pointer line for a comment, in the format `parse_pointers` accepts, checked by that
    same parser. Falls back, never drops: a note too long is cut to the note limit; a time the
    parser refuses (at or past the end) becomes a free-text pointer."""
    note = re.sub(r"\s+", " ", text).strip()
    limit = math.inf if duration_s is None else duration_s
    clock = _clock(int(at_s))
    for candidate in (f"{clock} | {note}",
                      f"{clock} | {note[:MAX_POINTER_NOTE_CHARS - 1]}…"):
        if not parse_pointers(candidate, limit).errors:
            return candidate
    free = note[:MAX_POINTER_NOTE_CHARS]
    if parse_pointers(free, limit).errors:  # text that looks like a time: label it, keep it
        free = f"note: {free}"[:MAX_POINTER_NOTE_CHARS]
    return free


def promote(comment_id: int, line: str) -> VideoComment | None:
    """Record the pointer line once (a second promotion is a no-op); the comment stays."""
    if on_mongo():
        with video_tx(True) as tx:
            promoted = tx.promote_comment(comment_id, line)
        return None if promoted is None else _row(promoted)
    with db.transaction() as conn:
        conn.execute("UPDATE video_comments SET pointer_line = ? WHERE id = ? AND "
                     "pointer_line IS NULL", (line, comment_id))
        row = conn.execute("SELECT * FROM video_comments WHERE id = ?", (comment_id,)).fetchone()
    return None if row is None else _row(row)


def pointer_text(slug: str, video_id: str) -> str:
    """Every promoted pointer of a video, one per line: the text the review takes as pointers."""
    return "\n".join(c.pointer_line for c in list_comments(slug, video_id) if c.pointer_line)
