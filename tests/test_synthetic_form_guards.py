"""X20(a)-(c) and the per-form cache key: the guards run on every value about to be typed,
model-written or rule-table, so a provider is never the way a real address, a dialable number
or an over-long value reaches a field. Provider stubbed. Contract: explore.md X20 (D-135).
"""

from __future__ import annotations

import re

import pytest
from synthetic_form_support import StubProvider, reply, text

from autotester.core.redact import Redactor
from autotester.schema.screen_graph import FormField
from autotester.stages import synthetic_values as sv

R = Redactor({})
ADDR = re.compile(r"[^\s@]+@([^\s@]+)")


def run(fields, *values, **kw):
    p = StubProvider(reply=reply(*values, **kw))
    return sv.form_values(fields, screen_title="T", provider=p, redactor=R)


def domains(s: str) -> list[str]:
    return [m.group(1).lower() for m in ADDR.finditer(s)]


# --- (a) email -------------------------------------------------------------------
def test_email_reply_is_rewritten_onto_the_fake_domain_keeping_the_local_part():
    assert run([text("e", type="email")], "jane@gmail.com") == ["jane@autotester.invalid"]


def test_email_domain_is_matched_case_insensitively():
    assert run([text("e", type="email")], "Jane@GMAIL.COM") == ["Jane@autotester.invalid"]


def test_non_address_in_an_email_field_becomes_an_address_on_the_fake_domain():
    [v] = run([text("contact", type="email")], "not an address")
    assert domains(v) == ["autotester.invalid"] and "@" in v


def test_every_address_inside_free_text_is_rewritten():
    [v] = run([text("note", role="textbox")], "write to a@x.org or b@y.net today")
    assert domains(v) == ["autotester.invalid", "autotester.invalid"]
    assert v.startswith("write to a@") and v.endswith(" today")


def test_rule_table_values_are_guarded_too():
    """No provider: the rule table's address is on the fake domain, and stays there."""
    [v] = sv.form_values([text("email", type="email")], screen_title="T", provider=None)
    assert domains(v) == ["autotester.invalid"]


# --- (b) phone -------------------------------------------------------------------
@pytest.mark.parametrize("f", [
    text("p", type="tel"), text("mobile_no"), text("x", label="Phone number"),
])
def test_phone_field_gets_zeros_never_the_model_value(f):
    assert run([f], "9876543210") == ["0000000000"]


def test_phone_field_keeps_its_own_existing_value():
    f = text("p", type="tel", existing="9123456789")
    assert run([f], "9876543210") == ["9123456789"]


def test_phone_existing_value_is_not_sent_to_the_model():
    fields = [text("p", type="tel", existing="9123456789"), text("college")]
    p = StubProvider(reply=reply("", "MIT", skip=(0,)))
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=R)
    assert out == ["9123456789", "MIT"] and "9123456789" not in p.prompts[0]


def test_phone_rule_table_value_is_not_dialable():
    """The rule table gives phone-ish names digits; the guard replaces them (X20(b))."""
    assert sv.form_values([text("phone_no")], screen_title="T", provider=None) == ["0000000000"]


# --- (c) maxlength ---------------------------------------------------------------
def test_value_is_capped_to_maxlength():
    assert run([text("n", maxlength=5)], "Massachusetts") == ["Massa"]


def test_capped_email_still_ends_on_the_fake_domain():
    [v] = run([text("e", type="email", maxlength=25)], "averyveryverylonglocal@gmail.com")
    assert len(v) <= 25 and v.endswith("@autotester.invalid")
    assert domains(v) == ["autotester.invalid"]


def test_email_field_is_skipped_when_the_cap_leaves_no_room():
    assert run([text("e", type="email", maxlength=19)], "a@b.com") == [None]
    assert run([text("e", type="email", maxlength=20)], "a@b.com") == ["a@autotester.invalid"]


def test_truncation_never_leaves_a_dangling_foreign_domain():
    """Free text cut mid-address must not leave 'x@autotester.inv' behind."""
    [v] = run([text("note", maxlength=30)], "contact me at jane@gmail.com please")
    assert len(v) <= 30 and all(d == "autotester.invalid" for d in domains(v))


def test_maxlength_zero_skips_the_field():
    assert run([text("n", maxlength=0)], "abc") == [None]


def test_phone_with_short_cap_stays_non_dialable():
    assert run([text("p", type="tel", maxlength=4)], "9876543210") == ["0000"]


def test_guards_apply_on_the_fallback_path():
    p = StubProvider(exc=RuntimeError("down"))
    fields = [text("email", type="email", maxlength=22), text("name", maxlength=6)]
    out = sv.form_values(fields, screen_title="T", provider=p, redactor=R)
    assert len(out[0]) <= 22 and out[0].endswith("@autotester.invalid")
    assert len(out[1]) <= 6


def test_password_field_is_never_typed():
    out = run([text("pw", type="password"), text("n")], "", "ok", skip=(0,))
    assert out == [None, "ok"]


# --- the per-form cache key and cache (X20(d), value side) ------------------------
def test_form_key_depends_on_the_field_set_not_on_values_or_limits():
    a = [text("college", label="College", existing="one", maxlength=10)]
    b = [text("college", label="College", existing="two", maxlength=99)]
    assert sv.form_key(a) == sv.form_key(b)
    assert sv.form_key(a) != sv.form_key([text("college", label="Institute")])
    assert sv.form_key(a) != sv.form_key([*a, text("city")])
    assert len(sv.form_key(a)) == 64


def test_second_occurrence_with_a_cache_makes_no_provider_call():
    fields = [text("college"), text("city")]
    cache: dict[str, list[str]] = {}
    p = StubProvider(reply=reply("MIT", "Boston"))
    first = sv.form_values(fields, screen_title="T", provider=p, redactor=R, cache=cache)
    second = sv.form_values(fields, screen_title="T", provider=p, redactor=R, cache=cache)
    assert first == second == ["MIT", "Boston"] and p.calls == 1
    p.reply = reply("a", "b", "c")
    sv.form_values([*fields, text("zip")], screen_title="T", provider=p, redactor=R, cache=cache)
    assert p.calls == 2


def test_cache_holds_raw_values_so_guards_still_apply_to_a_different_maxlength():
    cache: dict[str, list[str]] = {}
    p = StubProvider(reply=reply("Massachusetts"))
    sv.form_values([text("n")], screen_title="T", provider=p, redactor=R, cache=cache)
    out = sv.form_values([text("n", maxlength=4)], screen_title="T", provider=p,
                         redactor=R, cache=cache)
    assert out == ["Mass"] and p.calls == 1


def test_a_failed_call_is_not_cached():
    cache: dict[str, list[str]] = {}
    bad = StubProvider(exc=RuntimeError("x"))
    sv.form_values([text("n")], screen_title="T", provider=bad, redactor=R, cache=cache)
    assert cache == {}
    good = StubProvider(reply=reply("ok"))
    assert sv.form_values([text("n")], screen_title="T", provider=good, redactor=R,
                          cache=cache) == ["ok"]


def test_frontier_counter_default():
    from autotester.schema.screen_graph import CrawlFrontier

    assert CrawlFrontier().actions_since_new == 0
    assert CrawlFrontier.model_validate({"queue": []}).actions_since_new == 0


def test_form_field_forbids_extras():
    with pytest.raises(ValueError):
        FormField(name="x", surprise=1)
