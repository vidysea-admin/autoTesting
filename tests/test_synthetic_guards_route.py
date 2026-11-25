"""X19(n), route segments (amended 2026-11-23): when a per-record screen's title is withheld, the
route pattern sent in its place is judged segment by segment, a name in any segment goes as
`{slug}`, and the other segments stay so the model still sees what the form is for.

Stub provider, stub redactor with no declared secrets. No model, no browser.
Contract: qa/contracts/explore.md X19(n) "Route segments".
"""

from __future__ import annotations

import json
import re

import pytest
from synthetic_form_support import StubProvider, text

from autotester.core.redact import Redactor
from autotester.stages import synthetic_values as sv

R = Redactor({})


def shown(title: str, route: str) -> tuple[str, str]:
    """(screen_title as sent, the FORM_JSON part of the prompt) for one form on `route`."""
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("interest", label="Course interest")], screen_title=title,
                   url_template=route, provider=p, redactor=R)
    assert p.calls == 1
    body = p.prompts[0].split("FORM_JSON\n", 1)[1]
    return json.loads(body)["screen_title"], body


def names_absent(body: str, *words: str) -> bool:
    return not any(re.search(rf"(?<![a-z]){w}(?![a-z])", body, re.IGNORECASE) for w in words)


@pytest.mark.parametrize("title,route,sent,gone", [
    ("Student: Priya Sharma", "/students/priya-sharma-42", "/students/{slug}", ("priya", "sharma")),
    ("Student: Priya Sharma", "/students/priya-sharma/edit", "/students/{slug}/edit",
     ("priya", "sharma")),
    ("Priya Sharma", "/students/priya.sharma", "/students/{slug}", ("priya", "sharma")),
    ("Priya Sharma", "/students/psharma42", "/students/{slug}", ("psharma42",)),
    ("Student profile", "/students/{id}/notes/jane_doe", "/students/{id}/notes/{slug}",
     ("jane", "doe")),
])
def test_n_the_contract_examples_send_the_route_with_the_name_segment_as_slug(
        title: str, route: str, sent: str, gone: tuple[str, ...]):
    out, body = shown(title, route)
    assert out == sent and names_absent(body, *gone)


@pytest.mark.parametrize("title,route,sent", [
    ("Priya Sharma", "/profile", "/profile"),
    ("Students", "/students/{id}", "/students/{id}"),
    ("Students Overview", "/students/overview", "/students/overview"),  # one word is not a name
    ("Student profile", "/students/{id}/edit", "/students/{id}/edit"),
    ("Priya Sharma", "/students/{uuid}/{slug}", "/students/{uuid}/{slug}"),  # placeholders stay
    ("Priya Sharma", "/orders/12345", "/orders/12345"),  # no letter: not a name
    ("Priya Sharma", "/students/priya-kumar/edit", "/students/priya-kumar/edit"),  # one name word
])
def test_n_the_other_direction_segments_that_are_not_names_stay(title: str, route: str, sent: str):
    assert shown(title, route)[0] == sent


@pytest.mark.parametrize("route,sent", [
    ("/students/priya%20sharma/edit", "/students/{slug}/edit"),
    ("/s/priya42sharma/edit", "/s/{slug}/edit"),               # letter-digit change splits words
    ("/s/priya+sharma", "/s/{slug}"),
    ("/s/{id}/sharma_priya/notes", "/s/{id}/{slug}/notes"),
])
def test_n_a_segments_words_split_at_the_joiners_a_percent_20_and_digit_changes(
        route: str, sent: str):
    assert shown("Priya Sharma", route)[0] == sent


@pytest.mark.parametrize("route,sent", [
    ("/files/report.pdf", "/files/{slug}"), ("/orders/ab12", "/orders/{slug}"),
    ("/courses/data-science", "/courses/{slug}"), ("/x/a_b", "/x/{slug}"),
    ("/students/new", "/students/new"), ("/students/edit/overview", "/students/edit/overview"),
    ("/students/12-34/edit", "/students/12-34/edit"),  # not the last segment, no letter, no (A)
])
def test_n_b_the_last_segment_with_a_letter_and_a_digit_or_joiner_is_a_slug(route: str, sent: str):
    assert shown("Priya Sharma", route)[0] == sent


def test_n_b_applies_on_a_title_withheld_for_the_id_reason_too():
    assert shown("Courses", "/students/{id}/jane_doe")[0] == "/students/{id}/{slug}"


def test_n_a_needs_a_name_shaped_title():
    # `Student profile` is not name-shaped (lower-case second word), so (A) cannot apply to a
    # middle segment; the route still carries its `{id}` reason and (B) reads only the last one
    assert shown("Student profile", "/students/{id}/priya-sharma/edit")[0] == (
        "/students/{id}/priya-sharma/edit")


def test_n_a_one_word_name_segment_is_a_stated_limit_and_is_sent_as_it_is():
    out, _ = shown("Priya Sharma", "/students/psharma")
    assert out == "/students/psharma"


def test_n_a_rewritten_route_still_goes_through_the_outbound_mask():
    out, body = shown("Priya Sharma", "/students/98765_43210/priya.sharma")
    assert out == "" and "98765" not in body

