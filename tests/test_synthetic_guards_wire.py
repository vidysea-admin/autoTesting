"""Follow-up review points on the synthetic guards: what the typed-value call may send and what
an email field may type. X19(c) (no `{{` in a title or route), X19(g)/(k) (a select by `role`
override), X20(a) (digits in an address's local part), and the source staying free of look-alike
characters. Stub provider, no model, no browser. Contract: qa/contracts/explore.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from synthetic_form_support import StubProvider, text

from autotester.core.redact import Redactor
from autotester.stages import synthetic_guards as sg
from autotester.stages import synthetic_values as sv

R = Redactor({})
GRADES = [f"Grade {n}" for n in range(1, 21)]
FIVE = ["Grade 9", "Grade 10", "Grade 11", "Grade 12", "Other"]


def sent(title: str, route: str) -> tuple[StubProvider, dict]:
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("interest", label="Course interest")], screen_title=title,
                   url_template=route, provider=p, redactor=R)
    assert p.calls == 1  # the call is still made, the screen text is what goes missing
    return p, json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])


# --- X19(c): a placeholder in a screen title or a route is never sent ---------------------------
@pytest.mark.parametrize("title,route", [
    ("{{SECRET:PATHLYNKS_USER_PASSWORD}}", "/intake"), ("Edit {{SECRET:K}} now", "/intake"),
    ("{{", "/intake"), ("Priya Sharma", "/profile/{{SECRET:K}}"), ("Welcome {{SECRET:K}}", "/x"),
    ("Priya Sharma", "/a/{{SECRET:K}}"),
    ("Students", "/students/{id}/{{SECRET:K}}")])
def test_c_a_title_or_route_holding_an_opener_is_not_sent(title: str, route: str):
    p, body = sent(title, route)
    assert body["screen_title"] == "" and "{{" not in p.prompts[0].split("FORM_JSON\n", 1)[1]


@pytest.mark.parametrize("title,route,shown", [("Students", "/students/{id}", "/students/{id}"),
                                               ("Brace { } title", "/x", "Brace { } title")])
def test_c_single_braces_and_the_id_segment_are_still_sent(title: str, route: str, shown: str):
    assert sent(title, route)[1]["screen_title"] == shown


# --- X19(g)/(k): the option rules follow the options, not the role ------------------------------
def select(label: str, options: list[str], role: str = "textbox"):
    return text("grade", label=label, role=role, options=options)


@pytest.mark.parametrize("role", ["combobox", "listbox", "menu", "textbox", "button"])
@pytest.mark.parametrize("label,options", [
    ("Grade", [*GRADES, "Grade 21"]),                       # more than 20 options
    ("Grade", ["Grade 9", "9876543210"]),                    # an option the mask changes
    ("Grade", ["Grade 9", "priya@gmail.com"]),
    ("Assigned student", ["Grade 9", "Grade 10"]),           # a person label
    ("Student", ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"]),  # five plain options
    ("Counselor", ["A", "B"]),
])
def test_k_a_select_by_role_override_follows_the_same_rules(role: str, label: str,
                                                            options: list[str]):
    p = StubProvider(reply={"values": [{"index": 0, "value": "Grade 9"}]})
    out = sv.form_values([select(label, options, role)], screen_title="T", provider=p,
                         redactor=R)
    assert p.calls == 0 and out == [sv.synthetic_value("grade", "", role)]


@pytest.mark.parametrize("role", ["combobox", "listbox", "menu", "textbox"])
@pytest.mark.parametrize("options", [GRADES, FIVE])
def test_k_twenty_options_and_a_plain_label_are_still_asked(role: str, options: list[str]):
    p = StubProvider(reply={"values": [{"index": 0, "value": "Grade 9"}]})
    sv.form_values([select("Grade", options, role)], screen_title="T", provider=p, redactor=R)
    body = json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])
    assert p.calls == 1 and body["fields"][0]["options"] == options


def test_k_a_field_without_options_keeps_its_person_word_label():
    p = StubProvider(reply={"values": [{"index": 0, "value": "Robotics"}]})
    sv.form_values([text("student", label="Student interest")], screen_title="T", provider=p,
                   redactor=R)
    assert p.calls == 1


# --- X20(a): an email field keeps the local part (its digits are not zeroed) ---------------------
@pytest.mark.parametrize("value,typed", [
    ("9876543210@gmail.com", "9876543210@autotester.invalid"),
    ("jane@gmail.com", "jane@autotester.invalid"),
    ("jane2026@gmail.com", "jane2026@autotester.invalid"),
    ("9876543210", "9876543210@autotester.invalid")])
def test_a_an_email_field_keeps_the_local_part_and_ends_on_the_fake_domain(value: str, typed: str):
    assert sv.guard_value(text("e", type="email"), value) == typed


# --- the source holds no look-alike character and no lint opt-out -------------------------------
def test_the_guard_source_is_ascii_with_no_noqa():
    src = Path(sg.__file__).read_text(encoding="utf-8")
    assert src.isascii() and "noqa" not in src
