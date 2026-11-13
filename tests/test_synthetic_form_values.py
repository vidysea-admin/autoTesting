"""X19(b)-(e): the typed-value call. One provider.act per form, a narrow payload, a redactor
gate before the call, and every failure falling back to the rule table for that whole form.

Provider stubbed; no model, no browser. Contract: qa/contracts/explore.md X19 (D-135).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from synthetic_form_support import RaisingRedactor, StubProvider, basic_form, reply, text

from autotester.core.redact import Redactor
from autotester.schema.screen_graph import FormField, SyntheticFormValues
from autotester.stages import synthetic_values as sv

PROMPT = "synthetic_form_values_v1.md"


def rule(fields: list[FormField]) -> list[str]:
    return [sv.synthetic_value(f.name, "", f.role) for f in fields]


def test_one_call_per_form_never_per_field():
    """X19(b): three fields, one provider.act, through the prompt file and the schema."""
    fields = [*basic_form(), text("note", label="Comment")]
    p = StubProvider(reply=reply("MIT", "Boston", "Looks good"))
    out = sv.form_values(fields, screen_title="Profile", provider=p, redactor=Redactor({}))
    assert out == ["MIT", "Boston", "Looks good"]
    assert p.calls == 1
    assert p.prompt_files == [PROMPT]
    assert p.schemas == [SyntheticFormValues]


def test_prompt_is_a_file_not_an_inline_string():
    """X19(b): the prompt text sent starts with the committed prompt file's text."""
    body = (Path(sv.__file__).parents[1] / "prompts" / PROMPT).read_text(encoding="utf-8")
    p = StubProvider(reply=reply("a", "b"))
    sv.form_values(basic_form(), screen_title="T", provider=p, redactor=Redactor({}))
    assert p.prompts[0].startswith(body)


def test_form_with_no_typeable_field_makes_no_call():
    """X19(b): password-only, phone-only and empty forms never call the provider."""
    p = StubProvider(reply=reply("x"))
    for fields in ([], [text("pw", type="password")], [text("phone", type="tel")]):
        sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({}))
    assert p.calls == 0


def test_no_provider_returns_rule_values_and_makes_no_call():
    """X19(a)/(e): provider None gives the rule table's values, byte for byte."""
    fields = basic_form()
    assert sv.form_values(fields, screen_title="T", provider=None) == rule(fields)


def test_payload_carries_only_the_allowed_attributes():
    """X19(c): existing value, page body and a secret-bearing field never reach the prompt."""
    fields = [
        text("college", label="College", placeholder="MIT", existing="EXISTING-VALUE-123"),
        text("pass", label="Password", type="password"),
        text("tok", label="Token {{SECRET:PATHLYNKS_TOKEN}}"),
        FormField(name="level", role="combobox", label="Level", options=["UG", "PG"]),
    ]
    p = StubProvider(reply={"values": [{"index": 0, "value": "MIT"},
                                       {"index": 3, "value": "PG"}]})
    sv.form_values(fields, screen_title="Profile", provider=p, redactor=Redactor({"K": "hunter2"}))
    prompt = p.prompts[0]
    assert p.calls == 1
    for banned in ("EXISTING-VALUE-123", "BODY-TEXT-456", "{{SECRET", "hunter2", "Password"):
        assert banned not in prompt
    for wanted in ("College", "MIT", "Profile", "Level", '"UG"', '"PG"'):
        assert wanted in prompt


def test_redactor_gate_runs_before_the_call_and_falls_back():
    """X19(d): a raising assert_clean leaves the call count at 0; the form takes rule values."""
    fields = basic_form()
    p = StubProvider(reply=reply("MIT", "Boston"))
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=RaisingRedactor())
    assert p.calls == 0
    assert out == rule(fields)


def test_redactor_assert_clean_sees_the_full_prompt():
    """X19(d): the string the gate checks is the string the provider receives."""
    seen: list[str] = []

    class Spy:
        def assert_clean(self, t: str) -> None:
            seen.append(t)

    p = StubProvider(reply=reply("a", "b"))
    sv.form_values(basic_form(), screen_title="T", provider=p, redactor=Spy())
    assert seen == p.prompts


@pytest.mark.parametrize("bad", [
    {"values": [{"index": 0, "value": "MIT"}]},                           # missing field 1
    {"values": [{"index": 0, "value": "MIT"}, {"index": 1, "value": ""}]},  # empty value
    {"values": [{"index": 0, "value": "a"}, {"index": 0, "value": "b"}]},   # duplicate index
    {"values": [{"index": 0, "value": "a"}, {"index": 9, "value": "b"}]},   # unknown index
    {"values": [{"index": 0, "value": "a"}, {"index": 1, "value": "b"}], "next": "click"},
    {"values": [{"index": 0, "value": "a", "selector": "#go"}, {"index": 1, "value": "b"}]},
    "garbage", None, 42, {"values": "no"},
])
def test_invalid_reply_gives_rule_values_for_the_whole_form(bad):
    """X19(e): wrong shape, extra keys, missing or empty values => every value from the rules."""
    fields = basic_form()
    p = StubProvider(reply=bad)
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({}))
    assert out == rule(fields)
    assert p.calls == 1


@pytest.mark.parametrize("exc", [RuntimeError("boom"), TimeoutError("slow"), ValueError("x")])
def test_provider_error_gives_rule_values_and_never_raises(exc):
    """X19(e): a raising or timing-out provider never propagates; the next form still tries."""
    fields = basic_form()
    bad = StubProvider(exc=exc)
    assert sv.form_values(fields, screen_title="T", provider=bad,
                          redactor=Redactor({})) == rule(fields)
    good = StubProvider(reply=reply("MIT", "Boston"))
    assert sv.form_values(fields, screen_title="T", provider=good,
                          redactor=Redactor({})) == ["MIT", "Boston"]


def test_a_model_instance_reply_is_accepted():
    """X19(b): a provider that already validated the schema returns a model, not a dict."""
    r = SyntheticFormValues.model_validate(reply("MIT", "Boston"))
    p = StubProvider(reply=r)
    assert sv.form_values(basic_form(), screen_title="T", provider=p,
                          redactor=Redactor({})) == ["MIT", "Boston"]


def test_combobox_reply_must_be_an_option_else_caller_picks():
    """A select's value is one of its option texts; anything else is left to the caller ("")."""
    f = FormField(name="level", role="combobox", options=["UG", "PG"])
    ok = StubProvider(reply=reply("PG"))
    assert sv.form_values([f], screen_title="T", provider=ok, redactor=Redactor({})) == ["PG"]
    off = StubProvider(reply=reply("PhD"))
    assert sv.form_values([f], screen_title="T", provider=off, redactor=Redactor({})) == [""]


def test_schema_forbids_extras():
    """X19(f): no reply field can name a control, selector, URL, stop or order."""
    with pytest.raises(ValueError):
        SyntheticFormValues.model_validate({"values": [], "click": "#go"})
