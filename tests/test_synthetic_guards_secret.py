"""X20(l): no typed value is a secret placeholder, whatever its source (model reply, per-crawl
cache, replay) and however it is spelled; the login case still fills its own secrets.

Stub provider, stub session whose `fill` records, a counted `resolve`. No model, no browser.
Contract: qa/contracts/explore.md X20(l), C5 in qa/contracts/core-invariants.md.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from synthetic_form_support import StubProvider, reply, text
from test_execute import make_case, session_with_fake_page
from test_explore_ai_values import BIO, _site, _walk

from autotester.core.redact import Redactor
from autotester.schema.enums import Action, Outcome
from autotester.schema.flowspec import Step
from autotester.stages import explore_replay
from autotester.stages import synthetic_values as sv

NOTE = text("note", role="textbox")
RULE = sv.synthetic_value("note", "", "textbox")
OPENERS = ["{{SECRET:PATHLYNKS_USER_PASSWORD}}", "Use {{SECRET:K}} here", "{{secret:k}}", "{{",
           "ok {{ not closed", "a{{b"]


def counted(session) -> list[str]:
    """Wrap `session.secrets.resolve` so every call is recorded."""
    calls: list[str] = []
    real = session.secrets.resolve

    def resolve(value, url_or_host):
        calls.append(value)
        return real(value, url_or_host)

    session.secrets.resolve = resolve
    return calls


@pytest.mark.parametrize("value", OPENERS)
def test_l_a_model_reply_with_an_opener_is_not_typed(value: str):
    p = StubProvider(reply=reply(value))
    out = sv.form_values([NOTE], screen_title="T", provider=p, redactor=Redactor({}))
    assert out == [RULE] and "{{" not in out[0]


@pytest.mark.parametrize("value", OPENERS)
def test_l_the_check_is_last_a_rewrite_that_leaves_an_opener_still_stops(value: str):
    f = text("note", role="textbox", maxlength=300)
    assert "{{" not in (sv.guard_value(f, "x" * 5 + value) or "")
    assert "{{" not in (sv.guard_value(f, "evil.io " + value + " 98765.43210") or "")


# An email field never reaches the gate with an opener (its local part has no braces), so no test
# for one is kept here: it would pass with the gate deleted.
@pytest.mark.parametrize("value", ["jane%40gmail.com {{SECRET:K}}", "jane&#64;gmail.com {{",
                                   "jane%40gmail.com %7B%7BSECRET:K%7D%7D",
                                   "jane&#64;gmail.com &#123;&#123;SECRET:K}}"])
def test_l_a_decoded_address_beside_an_opener_still_stops_at_the_gate(value: str):
    """The address makes the guard type the decoded text; the opener it exposes is caught last."""
    out = sv.guard_value(NOTE, value)
    assert out == RULE and "{{" not in out


@pytest.mark.parametrize("value", ["{ }", "{x}", '{"a": 1}', "}}", "{a} {b}"])
def test_l_other_braces_are_typed_unchanged(value: str):
    assert sv.guard_value(NOTE, value) == value


def test_l_a_cache_row_holding_an_opener_is_a_miss_and_is_never_typed():
    fields = [NOTE]
    cache = {sv.form_key(fields): ["{{SECRET:K}}"]}
    p = StubProvider(reply=reply("Robotics"))

    out = sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({}), cache=cache)

    assert p.calls == 1 and out == ["Robotics"] and "{{" not in json.dumps(cache)
    quiet = sv.form_values(fields, screen_title="T", provider=None, redactor=Redactor({}),
                           cache={sv.form_key(fields): ["{{SECRET:K}}"]})
    assert quiet == [RULE]


def test_l_a_crawl_never_fills_an_opener_and_never_resolves_one(tmp_path, monkeypatch):
    seen: list[list[str]] = []
    p = StubProvider(reply=reply("{{SECRET:PATHLYNKS_USER_PASSWORD}}"))

    _, _, page = _walk(tmp_path, monkeypatch, _site(BIO), p, hook=lambda s: seen.append(counted(s)))

    assert page.fills and all("{{" not in v for _, v in page.fills)
    assert seen == [[]]


def test_l_the_seeded_cache_of_a_crawl_types_no_opener_and_resolves_nothing(tmp_path, monkeypatch):
    first = StubProvider(reply=reply("Robotics"))
    crawl, store, _ = _walk(tmp_path, monkeypatch, _site(BIO), first, crawl_id="crawl_SEED")
    path = store.paths.crawl_dir(crawl.id) / "form_values.json"
    saved = json.loads(path.read_text("utf-8"))
    saved["entries"] = {k: ["{{SECRET:K}}" for _ in row] for k, row in saved["entries"].items()}
    path.write_text(json.dumps(saved), "utf-8")
    seen: list[list[str]] = []

    def watch(session):
        seen.append(counted(session))

    for provider in (StubProvider(reply=reply("Chess club")), None):
        _, _, page = _walk(tmp_path, monkeypatch, _site(BIO), provider, crawl_id="crawl_SEED",
                           hook=watch)
        assert page.fills and all("{{" not in v for _, v in page.fills)
    assert all(calls == [] for calls in seen)


def test_l_a_recorded_opener_is_not_replayed(tmp_path, monkeypatch):
    fills: list[tuple[str, str]] = []
    el = SimpleNamespace(selector="input.bio", name="Bio", role="textbox")
    typed = explore_replay.TypedAction(node_id="n1", element=el, action=Action.FILL,
                                       value="{{SECRET:K}}")
    session = SimpleNamespace(fill=lambda sel, v: fills.append((sel, v)),
                              select_option=lambda sel, v: fills.append((sel, v)))
    rt = SimpleNamespace(session=session, typed={"n1": [typed]}, policy=None)
    monkeypatch.setattr(explore_replay, "_gated", lambda rt_, t: True)

    result = explore_replay.replay_fills(rt, "n1")

    assert fills == [] and result is not None  # refused with a reason, fill never received it


def test_l_the_typing_seam_gives_a_planned_opener_its_rule_value(tmp_path, monkeypatch):
    """What reaches `session.fill` from `_type_one` is judged, whatever planned it."""
    from test_explore_ai_values import _walk as walk

    from autotester.stages import explore_typing

    real = explore_typing._form_plan

    def poisoned(rt, node):
        return {k: ("{{SECRET:K}}" if v is not None else v) for k, v in real(rt, node).items()}

    monkeypatch.setattr(explore_typing, "_form_plan", poisoned)
    _, _, page = walk(tmp_path, monkeypatch, _site(BIO), StubProvider(reply=reply("Robotics")))
    assert page.fills and all("{{" not in v for _, v in page.fills)


# -- the other direction: the login case still fills its own secret -----------------------------
def test_l_the_login_case_still_fills_its_secret_and_resolves_it(tmp_path: Path):
    session = session_with_fake_page(tmp_path)
    resolved = counted(session)
    steps = [Step(order=1, action=Action.FILL, target="input[name=password]",
                  value="{{SECRET:PATHLYNKS_PASSWORD}}")]

    result = _run(make_case(steps), session)

    assert result.outcome is Outcome.COMPLETED
    assert session.page.filled["input[name=password]"] == "hunter2"
    assert resolved == ["{{SECRET:PATHLYNKS_PASSWORD}}"]


def _run(case, session):
    from autotester.stages.execute import run_case

    return run_case(case, session)
