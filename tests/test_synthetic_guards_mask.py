"""X19(m), X19(n): the outbound mask's six extra forms (AT-1436) and the per-record title rule.

Stub provider and a stub redactor with NO declared secrets, so `mask_pii` plus the extra mask
alone decide. No model, no browser. Contract: qa/contracts/explore.md X19(m)-(n), D-137 item 4.
"""

from __future__ import annotations

import json
import re

import pytest
from synthetic_form_support import StubProvider, text

from autotester.core.redact import Redactor
from autotester.stages import synthetic_guards as sg
from autotester.stages import synthetic_values as sv

R = Redactor({})
UNCHANGED = ["Grade 9", "2026-11-14", "Room 4 / Floor 2", "Q4 2026", "Step 2 of 10",
             "Grade 9 and Grade 10", "Tom &amp; Jerry", "Course interest"]


def outbound(t: str) -> str:
    """X19(g)/(m): the text as the call would see it."""
    return sg.mask_outbound(R.scrub(t))


def sent_prompt(placeholder: str) -> str:
    """The prompt a stub provider receives for a form whose one field carries `placeholder`."""
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("interest", label="Interest", placeholder=placeholder)],
                   screen_title="T", provider=p, redactor=R)
    assert p.calls == 1  # the placeholder changes: sent empty, the field still asked (X19(i))
    return p.prompts[0]


def assert_masked(t: str, *leaks: str) -> None:
    out = outbound(t)
    assert out != t, f"{t!r} must change under the outbound mask"
    assert not any(leak in out for leak in leaks), f"{leaks} survived in {out!r}"
    prompt = sent_prompt(t)
    assert not any(leak in prompt for leak in leaks), f"{leaks} reached the provider"


# --- X19(m) 1: digits split 4-4-2 or 2-4-4 ---------------------------------------------------
@pytest.mark.parametrize("t", ["9876 5432 10", "98 7654 3210", "call 9876 5432 10 now"])
def test_m1_a_phone_split_4_4_2_or_2_4_4_is_masked(t: str):
    assert_masked(t, "9876", "7654", "5432")


# --- X19(m) 2: / and _ between digit groups --------------------------------------------------
@pytest.mark.parametrize("t", ["98765/43210", "98765_43210", "ph 98765/43210"])
def test_m2_a_phone_with_slash_or_underscore_groups_is_masked(t: str):
    assert_masked(t, "98765", "43210")


# --- X19(m) 3: zero-width / format characters inside a number or an address ------------------
@pytest.mark.parametrize("ch", ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"])
def test_m3_zero_width_characters_inside_a_phone_are_masked(ch: str):
    assert_masked(f"98765{ch}43210", "98765", "43210")


@pytest.mark.parametrize("t", ["pri\u200bya@gmail.com", "priya@gm\u2060ail.com",
                               "priya@gmail\u200d.com", "priya\ufeff@gmail.com"])
def test_m3_zero_width_characters_inside_an_address_are_masked(t: str):
    assert_masked(t, "priya", "gmail", "gm")


# --- X19(m) 4: the 00 international prefix ---------------------------------------------------
@pytest.mark.parametrize("t", ["0091 98765 43210", "00919876543210", "ring 0044 7911 123456"])
def test_m4_a_phone_with_a_00_prefix_is_masked_whole(t: str):
    out = outbound(t)
    assert out != t and not re.search(r"\d{3}", out), out
    assert_masked(t, "0091", "9876", "0044", "7911")


# --- X19(m) 5: spaces around the at sign -----------------------------------------------------
@pytest.mark.parametrize("t", ["priya @ gmail.com", "priya@ gmail . com",
                               "write priya @ gmail.com"])
def test_m5_an_address_with_spaces_around_the_at_sign_is_masked(t: str):
    assert_masked(t, "priya", "gmail")


# --- X19(m) 6: the at sign as an HTML entity -------------------------------------------------
@pytest.mark.parametrize("t", ["priya&#64;gmail.com", "priya&#x40;gmail.com",
                               "priya&commat;gmail.com"])
def test_m6_an_address_with_an_entity_at_sign_is_masked(t: str):
    assert_masked(t, "priya", "gmail")


@pytest.mark.parametrize("t", UNCHANGED)
def test_m_the_other_direction_nothing_innocent_changes(t: str):
    assert outbound(t) == t
    assert sg.extra_mask(t) == t


def test_m_mask_pii_itself_is_byte_unchanged_for_these_forms():
    """X19(l): `core.redact.mask_pii` is not edited: the extra forms live in the new module."""
    from autotester.core.redact import mask_pii
    assert mask_pii("98765/43210") == "98765/43210" and mask_pii("priya @ gmail.com") == (
        "priya @ gmail.com")


# --- X19(n): a per-record screen's title is never sent; its route pattern is -------------------
def payload_of(title: str, url_template: str) -> tuple[StubProvider, dict]:
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("interest", label="Course interest")], screen_title=title,
                   url_template=url_template, provider=p, redactor=R)
    assert p.calls == 1  # the call is still made
    return p, json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])


def test_n_a_record_id_route_sends_the_pattern_and_not_the_name():
    p, body = payload_of("Priya Sharma", "/students/{id}")
    assert body["screen_title"] == "/students/{id}"
    assert "Priya Sharma" not in p.prompts[0] and body["fields"][0]["label"] == "Course interest"


def test_n_the_url_alone_is_enough_even_for_an_innocent_title():
    _, body = payload_of("Student profile", "/students/{id}")
    assert body["screen_title"] == "/students/{id}"


@pytest.mark.parametrize("title", ["Priya Sharma", "Edit Priya Sharma", "View Mary-Ann O'Neil",
                                   "Update Aman Kumar Rao"])
def test_n_a_person_name_shaped_title_alone_is_enough(title: str):
    p, body = payload_of(title, "/profile")
    assert body["screen_title"] == "/profile" and title.split()[-1] not in p.prompts[0]


@pytest.mark.parametrize("title,route", [("Students", "/students"), ("Student profile", "/me"),
                                         ("Edit Students", "/students"),
                                         ("Course Finder 2026", "/courses")])
def test_n_every_other_screen_keeps_the_title_as_before(title: str, route: str):
    _, body = payload_of(title, route)
    assert body["screen_title"] == title


def test_n_a_route_pattern_that_itself_changes_sends_neither():
    p, body = payload_of("Priya Sharma", "/students/{id}/98765_43210")
    assert body["screen_title"] == ""
    assert "Priya Sharma" not in p.prompts[0] and "98765" not in p.prompts[0]


def test_n_no_route_given_and_a_name_title_sends_nothing_for_it():
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("interest", label="Course interest")], screen_title="Priya Sharma",
                   provider=p, redactor=R)
    assert json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])["screen_title"] == ""


def test_n_is_per_record_reads_the_id_segment_and_the_name_shape():
    assert sg.is_per_record("Students", "/students/{id}")
    assert sg.is_per_record("Priya Sharma", "/profile")
    assert not sg.is_per_record("Students", "/students")
    assert not sg.is_per_record("", "")


# --- wiring: the crawl hands the node's route to the call, and the record holds guarded values --
def test_n_a_crawl_sends_the_route_pattern_of_a_record_screen_not_its_title(tmp_path, monkeypatch):
    from synthetic_form_support import reply
    from test_explore_ai_values import BIO, _walk

    home = [{"role": "link", "name": "Student", "selector": "a.s", "href": "/students/42"}]
    site = {"https://app.test/": home, "https://app.test/students/42": [BIO]}
    p = StubProvider(reply=reply("Robotics"))

    _walk(tmp_path, monkeypatch, site, p)

    body = json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])
    assert p.calls == 1 and body["screen_title"] == "/students/{id}"
    assert "students/42" not in p.prompts[0]


def test_x20_the_new_guards_cover_the_value_typed_and_the_value_recorded(tmp_path, monkeypatch):
    from synthetic_form_support import reply
    from test_explore_ai_values import BIO, _site, _walk

    p = StubProvider(reply=reply("&lt;b&gt; call 98765/43210 at evil.io"))

    crawl, store, page = _walk(tmp_path, monkeypatch, _site(BIO), p)

    [rec] = store.list_typed_values(crawl.id)
    assert rec.value == sv.synthetic_value("Bio", "input.bio", "textbox")  # markup: the rule value
    assert page.fills and all(v == rec.value for _, v in page.fills)


def test_x20_a_split_number_and_a_bare_host_are_guarded_in_the_record(tmp_path, monkeypatch):
    from synthetic_form_support import reply
    from test_explore_ai_values import BIO, _site, _walk

    p = StubProvider(reply=reply("call 98765/43210 at evil.io"))

    crawl, store, _ = _walk(tmp_path, monkeypatch, _site(BIO), p)

    [rec] = store.list_typed_values(crawl.id)
    assert rec.value == "call 0000000000 at autotester.invalid"
