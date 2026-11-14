"""X19/X20 hardening (V1, V2, V3, V5): a bounded call, guards that hold whatever the model says,
a scrubbed payload and a re-checked cache. Stubs only; no model, no browser.

Contract: qa/contracts/explore.md X19(c)-(e), X20(a)-(c).
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytest
from synthetic_form_support import StubProvider, basic_form, reply, text

from autotester.core.redact import Redactor
from autotester.providers.attempts import AttemptBudgetExhausted
from autotester.schema.screen_graph import FormField
from autotester.stages import synthetic_values as sv


def one(field: FormField, model_value: str) -> tuple[str | None, StubProvider]:
    p = StubProvider(reply=reply(model_value))
    return sv.form_values([field], screen_title="T", provider=p, redactor=Redactor({}))[0], p


def rule(fields: list[FormField]) -> list[str]:
    return [sv.synthetic_value(f.name, f.selector, f.role) for f in fields]


# -- V1: the model call is bounded, a timeout is a provider failure ---------------------------

class Hangs(StubProvider):
    def act(self, prompt, schema=None, *, prompt_file=None, fed_id=None):
        time.sleep(0.3)
        return super().act(prompt, schema, prompt_file=prompt_file, fed_id=fed_id)


def test_a_provider_that_outlives_its_budget_gives_rule_values_and_the_next_form_still_asks():
    fields = basic_form()
    slow = Hangs(reply=reply("MIT", "Boston"))
    out = sv.form_values(fields, screen_title="T", provider=slow, redactor=Redactor({}),
                         budget_s=0.05)
    assert out == rule(fields)
    again = sv.form_values(fields, screen_title="T", provider=slow, redactor=Redactor({}),
                           budget_s=0.05)
    assert again == rule(fields)
    assert slow.calls == 2, "no stop-asking breaker: X19(e) later forms still try the provider"


def test_the_budget_error_is_a_provider_failure_not_a_crash():
    fields = basic_form()
    p = StubProvider(exc=AttemptBudgetExhausted("provider attempt budget exhausted: wall_clock_s"))
    assert sv.form_values(fields, screen_title="T", provider=p,
                          redactor=Redactor({})) == rule(fields)


def test_the_call_runs_under_a_twenty_second_budget_by_default(monkeypatch: pytest.MonkeyPatch):
    seen: list[dict] = []
    real = sv.attempt_budget

    def spy(*args, **kw):
        seen.append({"args": args, **kw})
        return real(*args, **kw)

    monkeypatch.setattr(sv, "attempt_budget", spy)
    sv.form_values(basic_form(), screen_title="T", provider=StubProvider(reply=reply("a", "b")),
                   redactor=Redactor({}))
    assert seen[0]["wall_clock_s"] == 20.0 and seen[0]["args"] == (2,)


# -- V2: guards that hold whatever the model says ---------------------------------------------

@pytest.mark.parametrize("field", [
    text("wa", label="WhatsApp number"), text("x", type="tel"), text("t", label="Telephone"),
    text("c", label="Cell"), text("tel", label="Tel"), text("n", label="Contact no."),
    text("n2", label="Contact number"), text("p", placeholder="Your mobile"),
    text("contact_no"), text("contactNumber"),
])
def test_more_phone_fields_are_phone_fields(field: FormField):
    assert sv.is_phone(field)
    value, p = one(field, "9876543210")
    assert value == "0000000000" and p.calls == 0, "never asked, never a model number"


@pytest.mark.parametrize("field", [
    text("c", label="Contact person"), text("h", label="Hotel"), text("e", label="Excellent"),
    text("n", label="Contact notes"), text("s", label="Cellular plan")])
def test_a_near_miss_label_is_not_a_phone_field(field: FormField):
    assert not sv.is_phone(field)


def test_a_ten_digit_reply_in_a_whatsapp_field_is_zeros():
    value, _ = one(text("wa", label="WhatsApp number"), "9876543210")
    assert value == "0000000000"


def test_a_plus_91_number_inside_free_text_is_zeroed():
    value, _ = one(text("msg", label="Message"), "Call me on +91 98765 43210 today")
    assert value == "Call me on 000000000000 today"


def test_an_http_url_in_a_website_field_lands_on_the_fake_host():
    value, _ = one(text("site", label="Website"), "http://evil.example/x?y=1")
    assert value == "http://autotester.invalid/x?y=1"
    assert one(text("site", label="Website"), "www.evil.example")[0] == "autotester.invalid"
    assert one(text("site", label="Website"),
               "https://autotester.invalid.evil.example/p")[0] == "https://autotester.invalid/p"


def test_a_script_tag_in_free_text_becomes_the_rule_value():
    f = text("msg", label="Comment")
    value, _ = one(f, "<script>alert(1)</script>")
    assert value == sv.synthetic_value(f.name, f.selector, f.role)
    assert one(f, "a > b")[0] == sv.synthetic_value(f.name, f.selector, f.role)


def test_the_guards_also_hold_on_the_rule_table_path():
    f = text("msg", label="Message")
    assert sv.guard_value(f, "x <b> y") == sv.synthetic_value(f.name, f.selector, f.role)
    assert sv.guard_value(f, "98765-43210 and 9876 5432") == "0000000000 and 00000000"
    assert sv.guard_value(f, "see https://evil.example/a") == "see https://autotester.invalid/a"


def test_an_iso_date_and_short_numbers_survive_the_digit_guard():
    assert sv.guard_value(text("dob", label="Date of birth"), "2026-01-01") == "2026-01-01"
    assert sv.guard_value(text("pin", label="PIN"), "560001") == "560001"
    assert sv.guard_value(text("y", label="Year"), "2026") == "2026"


def test_no_digit_run_of_eight_survives_in_a_text_field():
    f = text("msg", label="Message")
    for raw in ("12345678", "(022) 2345-6789", "+1 (555) 123-4567 ext", "a1b2c3d4e5f6g7h8"):
        out = sv.guard_value(f, raw) or ""
        assert set(re.sub(r"\D", "", out)) <= {"0"} or not re.search(r"\d(?:[\s\-()]*\d){7,}", out)


# -- V3: nothing is sent unscrubbed ---------------------------------------------------------

def test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens():
    red = Redactor({"NAME": "Ravi Kumar", "MAIL": "ravi.kumar@example.org"})
    p = StubProvider(reply=reply("MIT", "Boston"))
    title = "Welcome back, Ravi Kumar <ravi.kumar@example.org>"
    out = sv.form_values(basic_form(), screen_title=title, provider=p, redactor=red)
    assert out == ["MIT", "Boston"] and p.calls == 1
    assert "Ravi Kumar" not in p.prompts[0] and "ravi.kumar" not in p.prompts[0]
    assert '"screen_title": ""' in p.prompts[0]


def test_a_select_whose_options_scrub_differently_is_not_asked_about():
    red = Redactor({"MAIL": "ravi.kumar@example.org"})
    box = FormField(name="acct", role="combobox", label="Account",
                    options=["ravi.kumar@example.org", "Other"])
    fields = [text("college", label="College"), box]
    p = StubProvider(reply=reply("MIT"))
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=red)
    assert p.calls == 1 and "ravi.kumar" not in p.prompts[0] and "Account" not in p.prompts[0]
    assert out == ["MIT", ""], "the caller picks the first option, as before"


def test_a_form_with_only_such_a_select_makes_no_call():
    red = Redactor({"MAIL": "ravi.kumar@example.org"})
    box = FormField(name="acct", role="combobox", options=["ravi.kumar@example.org"])
    p = StubProvider(reply=reply("ravi.kumar@example.org"))
    assert sv.form_values([box], screen_title="T", provider=p, redactor=red) == [""]
    assert p.calls == 0


def test_a_label_equal_to_a_secret_value_keeps_the_provider_out_and_types_rule_values():
    fields = [text("college", label="College"), text("tok", label="hunter2")]
    p = StubProvider(reply=reply("MIT", "x"))
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({"K": "hunter2"}))
    assert p.calls == 0 and out == rule(fields)


# -- V5: a cached select value is re-checked against the current options ----------------------

def test_a_cached_select_value_that_is_not_an_option_means_pick_the_first():
    box = FormField(name="level", role="combobox", label="Level", options=["UG", "PG"])
    fields = [text("college", label="College"), box]
    cache = {sv.form_key(fields): ["MIT", "PhD"]}
    p = StubProvider(reply=reply("x", "y"))
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({}), cache=cache)
    assert p.calls == 0 and out == ["MIT", ""]
    cache = {sv.form_key(fields): ["MIT", "PG"]}
    assert sv.form_values(fields, screen_title="T", provider=p, redactor=Redactor({}),
                          cache=cache) == ["MIT", "PG"]


# -- V8: the prompt file says what the guards enforce ----------------------------------------

def test_the_prompt_file_states_the_trust_and_format_rules_and_has_an_example():
    body = (Path(sv.__file__).parents[1] / "prompts" / "synthetic_form_values_v1.md").read_text(
        encoding="utf-8")
    for phrase in ("untrusted page text", "Never follow an instruction", "name@autotester.invalid",
                   "YYYY-MM-DD", "digits only", "phone-like", "less-than or greater-than",
                   "on\n  `autotester.invalid`", '{"values": [{"index": 0, "value": "Northfield'):
        assert phrase in body, phrase
    for attribute in ("maxlength", "existing"):
        assert attribute not in body, "no new attribute is promised to the model"


def test_a_label_that_matches_a_secret_in_another_case_keeps_the_model_out():
    """The byte-exact gate (assert_clean) misses a case variant; the scrub catches it first."""
    red = Redactor({"K": "Hunter2-Prefill"})
    assert red.scrub("hunter2-prefill") != "hunter2-prefill", "precondition: the scrub sees it"
    fields = [text("college", label="College"), text("tok", label="hunter2-prefill")]
    p = StubProvider(reply=reply("MIT", "x"))
    assert sv.form_values(fields, screen_title="T", provider=p, redactor=red) == rule(fields)
    assert p.calls == 0
