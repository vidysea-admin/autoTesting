"""Product-map cards, recorded journeys, and guarded learned-frame serving."""

from __future__ import annotations

import re
from html import escape
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from autotester.core.path_pii import safe_path
from autotester.core.redact import Redactor, mask_pii, mask_pii_keep_labels
from autotester.core.urls import screen_url_pattern
from autotester.schema.enums import Action
from autotester.schema.flowspec import ExpectedState, Flow, SourceRef, Step
from autotester.store.run_store import local_blob
from autotester.ui import theme
from autotester.ui.helpers import _load_project_or_404, _require_safe_id

router = APIRouter()
_FRAME_RE = re.compile(r"^\d{8}\.png$")


def _journey_html(journey) -> str:
    stops = "".join(
        f"<li><span class='tree-node'><strong>{escape(stop.name)}</strong>"
        f"<span class='meta'> {stop.t_start:.1f}s"
        f"{' · ' + escape(stop.what_user_does) if stop.what_user_does else ''}</span>"
        "</span></li>"
        for stop in journey.stops
    ) or "<li><span class='meta'>no stops learned</span></li>"
    return theme.card(f"<ul class='flow-tree'>{stops}</ul>", title=escape(journey.label))


def review_text(value: str, redactor: Redactor) -> str:
    """Escaped display text. Free-form labels can themselves contain private URL details."""
    clean = redactor.scrub(value)
    if re.search(r"\?\S|/\S*#\S|//[^/\s]*@", clean):
        return "Details withheld"
    return escape(mask_pii_keep_labels(clean))


def _identifier(value: str, redactor: Redactor) -> str:
    if (redactor.scrub(value) != value or mask_pii(value) != value
            or not re.fullmatch(r"[\w.-]+", value)):
        return "Identifier withheld"
    return escape(value)


def review_route(value: str | None, redactor: Redactor) -> str:
    """Only the normalized path of an observed screen or navigation target."""
    if not value or not value.strip() or value.lstrip().startswith(("?", "#")):
        return "Unknown screen"
    try:
        raw = redactor.scrub(value.strip())
        if "://" in raw and urlsplit(raw).scheme.lower() not in {"http", "https"}:
            return "Route withheld"
        path = screen_url_pattern(raw)
    except ValueError:  # legacy malformed URL
        return "Route withheld"
    return review_text(safe_path(path), redactor) if path else "Unknown screen"


def _pattern(value: str, redactor: Redactor) -> str:
    """Keep the stored assertion pattern, including globs, wherever it is safe to show."""
    clean = redactor.scrub(value)
    try:
        parts = urlsplit(clean)
    except ValueError:
        return "Pattern withheld"
    if parts.scheme and parts.scheme.lower() not in {"http", "https"}:
        return "Pattern withheld"
    path = "/".join(segment.partition(";")[0] for segment in parts.path.split("/"))
    visible = urlunsplit((parts.scheme, parts.netloc.rsplit("@", 1)[-1], safe_path(path), "", ""))
    display = review_text(visible, redactor)
    if visible != value:
        display += " (details withheld)"
    return display


def _expectations(expected: ExpectedState, redactor: Redactor) -> str:
    rows = []
    for label, values, render in (
        ("Expected URL", [expected.url], _pattern),
        ("Visible text", expected.visible_text, review_text),
        ("Absent text", expected.absent_text, review_text),
        ("DOM selector", expected.dom_asserts, review_text),
        ("Visual signal", [expected.visual_signal], review_text),
        ("Network pattern", expected.network, _pattern),
    ):
        for value in values:
            if value:
                rows.append(f"<dt>{label}</dt><dd><code>{render(value, redactor)}</code></dd>")
    return f"<dl>{''.join(rows)}</dl>" if rows else "<p>No expected result recorded.</p>"


def _source_html(ref: SourceRef | None, redactor: Redactor) -> str:
    if ref is None:
        return "<p>No source recorded.</p>"
    parts = [_identifier(ref.source_id, redactor) if ref.source_id else "Source ID unrecorded"]
    locator = (ref.locator or "").strip()
    if locator:
        if locator.lower().startswith(("/", "http://", "https://")):
            location = review_route(locator, redactor)
        elif re.fullmatch(r"edge_[0-9a-f]{12}|document|text|email body|"
                          r"(?:page|section|line) \d+(?:\.\d+)*|"
                          r"segment \d+ \(\d+(?:\.\d+)?-\d+(?:\.\d+)?s\)", locator):
            location = review_text(locator, redactor)
        else:
            location = "Locator withheld"
        parts.append(f"Locator <code>{location}</code>")
    for label, seconds in (("Start", ref.t_start), ("End", ref.t_end)):
        if seconds is not None:
            parts.append(f"{label} {str(seconds).removesuffix('.0')}s")
    return f"<p><strong>Source</strong> {' · '.join(parts)}</p>"


def _step_html(step: Step, screen: str, target: str, redactor: Redactor) -> str:
    return (f"<li value='{step.order}'><strong>{step.action.value}</strong> <code>{target}</code>"
            f"<p>Acted on <code>{screen}</code></p>"
            f"{_expectations(step.expected, redactor)}{_source_html(step.source_ref, redactor)}"
            "</li>")


def learned_flow_html(flow: Flow, position: int, routes: dict[str, str], redactor: Redactor) -> str:
    """One focusable disclosure in stored order. A recorded exit is separate from a step check."""
    route_sequence, steps = [], []
    for step in flow.steps:
        screen = routes.get(step.screen_id or "", "Unknown screen") if step.screen_id else (
            "Unknown screen")
        if step.action is Action.NAVIGATE:
            target = review_route(step.target, redactor)
            route_sequence.append(target)
        else:
            target = review_text(step.target, redactor)
            route_sequence.append(screen)
        steps.append(_step_html(step, screen, target, redactor))
    route = " → ".join(route_sequence) or "No steps recorded"
    exit_route = ""
    if flow.exit_screen is not None:
        exit_route = f" · Flow exit {routes.get(flow.exit_screen, 'Unknown screen')}"
    count = f"{len(steps)} step{'s' if len(steps) != 1 else ''}"
    return (f"<details><summary><strong>Flow {position} · {review_text(flow.name, redactor)}"
            f"</strong> · {count} · <code>{_identifier(flow.id, redactor)}</code>"
            f"<span class='meta'> · {route}{exit_route}</span></summary>"
            f"<ol>{''.join(steps)}</ol></details>")


def _screen_card(slug: str, screen) -> str:
    image = ""
    if screen.frame_ref:
        parts = screen.frame_ref.split("/")
        if len(parts) == 4:
            image = (
                f"<img loading='lazy' alt='{escape(screen.name)}' "
                f"src='/projects/{escape(slug)}/frames/{escape(parts[1])}/{escape(parts[3])}'>"
            )
    fields = ", ".join(escape(value) for value in screen.fields) or "—"
    controls = ", ".join(escape(value) for value in screen.ui_elements) or "—"
    visits = ", ".join(
        f"{escape(visit.source_id)} @ {visit.t_start:.1f}s" for visit in screen.visits
    )
    body = (
        image + f"<p>{escape(screen.purpose or 'Purpose not learned yet.')}</p>"
        f"<p><strong>URL</strong> <code>{escape(screen.url_pattern or '—')}</code></p>"
        f"<p><strong>Fields</strong> {fields}</p>"
        f"<p><strong>Controls</strong> {controls}</p>"
        f"<p class='meta'>{len(screen.visits)} visit(s): {visits}</p>"
    )
    return theme.card(body, title=escape(screen.name))


@router.get("/projects/{slug}/product-map", response_class=HTMLResponse)
def product_map_page(slug: str) -> str:
    store, project = _load_project_or_404(slug)
    screen_map = store.load_screen_map()
    name = escape(project.name)
    crumbs = theme.breadcrumb(("Projects", "/"), (name, f"/projects/{slug}"),
                              ("Product map", None))
    if screen_map is None:
        body = crumbs + "<h1>Product map</h1>" + theme.empty_state(
            "🗺", "No analysed recording has produced a product map yet.",
            f"<a class='btn' href='/projects/{escape(slug)}/sources'>Analyze a recording</a>",
        )
        return theme.page(f"{name} · Product map", body, active_slug=slug)
    screens = "".join(_screen_card(slug, screen) for screen in screen_map.screens)
    journeys = "".join(_journey_html(journey) for journey in screen_map.journeys)
    body = (
        crumbs + "<h1>Product map</h1>"
        f"<p class='subtitle'>{len(screen_map.screens)} learned screen(s) across "
        f"{len(screen_map.source_ids)} recording(s).</p>"
        + (f"<div class='project-grid'>{screens}</div>" if screens else
           theme.empty_state("🗺", "The analyses contain no screens."))
        + theme.card(journeys or "<p class='meta'>no journeys learned</p>",
                     title="Recorded journeys")
    )
    return theme.page(f"{name} · Product map", body, active_slug=slug)


@router.get("/projects/{slug}/frames/{source_id}/{name:path}")
def learned_frame(slug: str, source_id: str, name: str) -> FileResponse:
    store, _project = _load_project_or_404(slug)
    _require_safe_id(source_id, "source_id")
    if not _FRAME_RE.fullmatch(name):
        raise HTTPException(400, "invalid frame name")
    path = local_blob(store.paths.source_frames_dir(source_id) / name)
    if not path.is_file():
        raise HTTPException(404, "frame not found")
    return FileResponse(path, media_type="image/png")
