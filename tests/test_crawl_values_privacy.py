"""X19(g)-(k), X20(e): what the typed-value call may send, and what the typed-value record writes.

Stub provider, a stub redactor with NO declared secrets for the mask cases (so `mask_pii` alone
decides), the fake site for the record cases. No model, no browser.
Contract: qa/contracts/explore.md X19(g)-(l), X20(e).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from synthetic_form_support import StubProvider, text
from test_explore_ai_values import BIO, NAME, _site
from test_explore_ai_values_hardening import _run

from autotester.core.redact import Redactor
from autotester.schema.enums import IssueKind
from autotester.schema.screen_graph import FormField, TypedValueRecord
from autotester.stages import explore_summary
from autotester.stages import synthetic_values as sv
from autotester.store.project_store import ProjectStore

NO_SECRETS = Redactor({})


def ask(fields: list[FormField], provider: StubProvider, *, title: str = "T",
        cache: dict[str, list[str]] | None = None) -> list[str | None]:
    return sv.form_values(fields, screen_title=title, provider=provider, redactor=NO_SECRETS,
                          cache=cache)


def sent(p: StubProvider) -> dict[str, Any]:
    """The FORM_JSON the stub received (the prompt file's own example is not part of it)."""
    return json.loads(p.prompts[0].split("FORM_JSON\n", 1)[1])


def indices(p: StubProvider) -> list[int]:
    return [row["index"] for row in sent(p)["fields"]]


def box(label: str, options: list[str], name: str = "pick") -> FormField:
    return FormField(name=name, role="combobox", label=label, options=options)


def only(*pairs: tuple[int, str]) -> dict[str, Any]:
    return {"values": [{"index": i, "value": v} for i, v in pairs]}


# -- X19(g): nothing that changes under the mask is sent ---------------------------------------

def test_an_undeclared_email_name_phone_never_reach_the_prompt():
    fields = [text("email", label="Contact", placeholder="name@example.com"),
              box("Intake", ["9876543210", "Spring"])]
    p = StubProvider(reply=only((0, "Hello there")))

    ask(fields, p, title="Edit Priya Sharma (priya@gmail.com)")

    assert p.calls == 1
    for banned in ("priya@gmail.com", "Priya Sharma", "name@example.com", "9876543210"):
        assert banned not in p.prompts[0], banned


# -- X19(h): the title -------------------------------------------------------------------------

def test_a_title_that_changes_is_sent_empty_and_the_call_still_happens():
    p = StubProvider(reply=only((0, "MIT")))
    ask([text("college", label="College")], p, title="Hello Ravi Kumar ravi@gmail.com")
    assert p.calls == 1 and sent(p)["screen_title"] == ""


def test_a_title_that_does_not_change_is_sent_as_it_is():
    p = StubProvider(reply=only((0, "MIT")))
    ask([text("college", label="College")], p, title="Edit profile")
    assert sent(p)["screen_title"] == "Edit profile"


# -- X19(i): the placeholder -------------------------------------------------------------------

def test_a_placeholder_that_changes_goes_empty_and_its_field_is_still_asked():
    field = text("mail", label="Contact", placeholder="you@example.com")
    p = StubProvider(reply=only((0, "Hello there")))

    out = ask([field], p)

    assert p.calls == 1 and out == ["Hello there"]
    assert "you@example.com" not in p.prompts[0] and indices(p) == [0]
    assert "Contact" in p.prompts[0]


def test_a_phone_number_in_a_placeholder_goes_empty_too():
    p = StubProvider(reply=only((0, "Hello there")))
    out = ask([text("n", label="Nickname", placeholder="+91 98765 43210")], p)
    assert out == ["Hello there"] and "98765" not in p.prompts[0]


# -- X19(j): a name or label that changes drops that field alone -------------------------------

def _two() -> list[FormField]:
    return [text("a", label="Reach me at a.b@gmail.com"), text("b", label="Course interest")]


def test_a_label_with_an_email_drops_that_field_alone():
    fields = _two()
    p = StubProvider(reply=only((1, "Robotics")))

    out = ask(fields, p)

    assert p.calls == 1 and "Course interest" in p.prompts[0]
    assert "a.b@gmail.com" not in p.prompts[0] and indices(p) == [1]
    assert out == [sv.guard_value(fields[0], sv.synthetic_value("a", "", "textbox")), "Robotics"]


def test_a_dropped_field_does_not_break_the_per_form_cache():
    p = StubProvider(reply=only((1, "Robotics")))
    cache: dict[str, list[str]] = {}
    first = ask(_two(), p, cache=cache)
    again = ask(_two(), p, cache=cache)
    assert p.calls == 1 and again == first


def test_a_name_with_a_phone_number_drops_that_field_and_an_only_field_makes_no_call():
    p = StubProvider(reply=only((0, "x")))
    out = ask([text("call 98765 43210", label="Nickname")], p)
    assert p.calls == 0 and len(out) == 1 and out[0]


def test_a_label_the_run_redactor_changes_still_takes_the_whole_form_out():
    p = StubProvider(reply=only((0, "MIT"), (1, "x")))
    fields = [text("college", label="College"), text("tok", label="hunter2")]
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({"K": "hunter2"}))
    assert p.calls == 0 and out[0] != "MIT"


# -- X19(k): selects ---------------------------------------------------------------------------

def _asked_select_out(select: FormField) -> None:
    p = StubProvider(reply=only((0, "MIT")))
    out = ask([text("college", label="College"), select], p)
    assert p.calls == 1 and out[0] == "MIT" and out[1] == ""
    assert indices(p) == [0] and select.options[0] not in p.prompts[0]


def test_a_select_with_an_option_that_changes_is_not_asked():
    _asked_select_out(box("Account", ["priya@gmail.com", "Other"]))


def test_a_select_with_twenty_one_options_is_not_asked_and_twenty_stay_in():
    _asked_select_out(box("Course", [f"Branch {chr(65 + i)}" for i in range(21)]))
    p = StubProvider(reply=only((0, "MIT"), (1, "Branch B")))
    out = ask([text("college", label="College"), box("Course", [f"Branch {chr(65 + i)}"
                                                                for i in range(20)])], p)
    assert indices(p) == [0, 1] and out[1] == "Branch B"


@pytest.mark.parametrize("label", [
    "Select student", "Counsellor", "Counselor", "Applicant", "Candidate", "Parent", "Guardian",
    "Teacher", "User", "Member", "Lead owner", "Assign to", "Owner", "assigned_to", "Full name"])
def test_a_select_labelled_for_a_person_is_not_asked(label: str):
    _asked_select_out(box(label, ["Aman", "Riya"]))


def test_a_select_whose_name_is_the_person_word_is_not_asked():
    _asked_select_out(box("Pick one", ["Aman", "Riya"], name="student_id"))


def test_a_short_select_with_a_plain_label_is_still_asked():
    grade = box("Grade", ["Grade 9", "Grade 10", "Grade 11", "Grade 12", "Other"])
    p = StubProvider(reply=only((0, "MIT"), (1, "Grade 11")))

    out = ask([text("college", label="College"), grade], p)

    assert p.calls == 1 and out == ["MIT", "Grade 11"]
    assert sent(p)["fields"][1]["options"] == grade.options


# -- X20(e): the typed-value record on disk ----------------------------------------------------

def test_a_selector_with_a_declared_secret_is_masked_on_disk_but_typed_as_it_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    leaky = {**BIO, "selector": "input.bio-hunter2"}

    def declare(session: Any) -> None:
        session.secrets.redactor = lambda: Redactor({"K": "hunter2"})

    crawl, store, page = _run(tmp_path, monkeypatch, _site(leaky), None, hook=declare)

    assert [s for s, _ in page.fills] == ["input.bio-hunter2"]
    line = (store.paths.crawl_dir(crawl.id) / "typed_values.jsonl").read_text("utf-8")
    assert "hunter2" not in line and "[REDACTED" in json.loads(line)["selector"]
    assert json.loads(line)["crawl_id"] == crawl.id and json.loads(line)["node_id"]


def _evidence(store: ProjectStore, crawl_id: str) -> list[Any]:
    return [i for i in store.list_crawl_issues(crawl_id)
            if i.kind is IssueKind.EVIDENCE and "typed value not recorded" in i.detail]


def test_a_failing_add_typed_value_is_one_issue_and_the_typed_action_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(self: Any, record: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(ProjectStore, "add_typed_value", boom)

    crawl, store, page = _run(tmp_path, monkeypatch, _site(BIO), None)

    found = _evidence(store, crawl.id)
    assert len(found) == 1 and "disk full" in found[0].detail
    assert len(page.fills) == 1 and crawl.stop_reason == "frontier empty"
    assert any(e.target == "input.bio" for e in store.list_edges(crawl.id))


def test_a_record_that_cannot_be_built_is_the_same_issue_and_the_action_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = explore_summary.scrubbed

    def boom(rt: Any, model: Any) -> Any:
        if isinstance(model, TypedValueRecord):
            raise ValueError("scrub broke")
        return real(rt, model)

    monkeypatch.setattr(explore_summary, "scrubbed", boom)

    crawl, store, page = _run(tmp_path, monkeypatch, _site(NAME), None)

    found = _evidence(store, crawl.id)
    assert len(found) == 1 and "scrub broke" in found[0].detail
    assert len(page.fills) == 1 and store.list_typed_values(crawl.id) == []


# -- review follow-ups: the mask is judged on the full text, each person word stands alone -----

FILLER = "x" * 250


def test_the_mask_is_judged_on_the_full_text_before_any_clip():
    p = StubProvider(reply=only((0, "MIT")))
    fields = [text("college", label="College"),
              text("a", label=f"{FILLER} a@b.com"),
              text("b", label="Other", placeholder=f"{FILLER} a@b.com"),
              box("Course", [f"{'y' * 120} a@b.com", "Other"])]
    ask(fields, p, title=f"{FILLER} a@b.com")
    assert p.calls == 1 and indices(p) == [0, 2]
    assert "a@b.com" not in p.prompts[0] and sent(p)["screen_title"] == ""
    assert sent(p)["fields"][1].get("placeholder") is None


@pytest.mark.parametrize("label", ["Lead source", "Assignment type", "User type", "Member plan"])
def test_each_person_word_alone_keeps_its_select_out(label: str):
    _asked_select_out(box(label, ["Aman", "Riya"]))


@pytest.mark.parametrize("label", ["Misleading", "Superuser", "Reassign"])
def test_a_person_word_in_the_middle_of_a_word_does_not(label: str):
    p = StubProvider(reply=only((0, "MIT"), (1, "Riya")))
    out = ask([text("college", label="College"), box(label, ["Aman", "Riya"])], p)
    assert indices(p) == [0, 1] and out[1] == "Riya"


def test_a_declared_secret_in_a_title_or_option_and_a_pii_label_together():
    red = Redactor({"K": "hunter2"})
    fields = [text("a", label="Reach me at a.b@gmail.com"), text("b", label="Course interest"),
              box("Intake", ["hunter2", "Spring"], name="intake")]
    p = StubProvider(reply=only((1, "Robotics")))

    out = sv.form_values(fields, screen_title="Hello hunter2", provider=p, redactor=red)

    assert p.calls == 1 and indices(p) == [1] and sent(p)["screen_title"] == ""
    assert "hunter2" not in p.prompts[0] and "a.b@gmail.com" not in p.prompts[0]
    assert out[1] == "Robotics" and out[2] == ""


# -- X19(l): the stated limits are pinned as they are, so a silent widening or narrowing shows ---

def test_a_name_shaped_title_is_withheld_but_a_name_in_a_field_name_or_select_option_is_sent():
    fields = [text("Priya Sharma"), box("Advisor", ["Priya Sharma", "Aman Rao"])]
    p = StubProvider(reply=only((0, "Hello there"), (1, "Aman Rao")))

    ask(fields, p, title="Edit Priya Sharma")

    assert p.calls == 1 and indices(p) == [0, 1]
    assert sent(p)["screen_title"] == ""  # X19(n) (D-137): a name-shaped title is not sent
    assert sent(p)["fields"][0]["name"] == "Priya Sharma"
    assert sent(p)["fields"][1]["options"] == ["Priya Sharma", "Aman Rao"]
