"""X20(g)-(k): the guards on a typed free-text value (AT-1449): digit runs, real dates only, URL
forms, encoded markup, and where they live. Stub provider; the reply is run through `form_values`
exactly as the crawler does, so the recorded value is the guarded one. No model, no browser.
Contract: qa/contracts/explore.md X20(g)-(k), D-137 item 4.
"""

# ruff: noqa: RUF001  (look-alike characters are the point: they are the bypass forms under test)
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pytest
from synthetic_form_support import StubProvider, reply, text

from autotester.core.redact import Redactor
from autotester.stages import synthetic_guards as sg
from autotester.stages import synthetic_values as sv

R = Redactor({})
NOTE = text("note", role="textbox")
RULE = sv.synthetic_value("note", "", "textbox")


def typed(value: str, field=NOTE) -> str | None:
    """What gets typed for a stub reply `value` (the real form_values path, one text field)."""
    return sv.form_values([field], screen_title="T",
                          provider=StubProvider(reply=reply(value)), redactor=R)[0]


def only_zero_digits(s: str) -> bool:
    return all(c == "0" for c in s if unicodedata.category(c) == "Nd")


def hosts(s: str) -> set[str]:
    """Every host-looking token left in `s` (scheme-less, scheme://, //host, ip) lower-cased."""
    found = set(re.findall(r"(?:[a-z][a-z0-9+.\-]*:)?//([^\s/?#]+)", s, re.IGNORECASE))
    found |= set(re.findall(r"(?<![\w@.\-/])((?:[a-z0-9\-]+\.)+[a-z]{2,})(?![\w\-])", s, re.I))
    found |= set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", s))
    return {h.lower().rstrip(".") for h in found}


# --- (g) digit runs: one test per separator family --------------------------------------------
@pytest.mark.parametrize("value", ["98765.43210", "ph 98765.43210 ok"])
def test_g_dot_separator(value: str):
    assert only_zero_digits(typed(value))


@pytest.mark.parametrize("value", ["98765/43210", "98765_43210"])
def test_g_slash_and_underscore_separators(value: str):
    assert only_zero_digits(typed(value))


def test_g_middle_dot_separator():
    assert only_zero_digits(typed("98765\u00b743210"))


@pytest.mark.parametrize("sep", ["\u00a0", "\u2003", "\u202f", "\u3000", "\u2009"])
def test_g_non_breaking_and_other_unicode_spaces(sep: str):
    assert only_zero_digits(typed(f"98765{sep}43210"))


@pytest.mark.parametrize("sep", ["\u2013", "\u2014", "\u2212"])
def test_g_en_dash_em_dash_and_minus_sign(sep: str):
    assert only_zero_digits(typed(f"98765{sep}43210"))


@pytest.mark.parametrize("sep", ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"])
def test_g_zero_width_and_other_format_characters(sep: str):
    assert only_zero_digits(typed(f"98765{sep}43210"))


@pytest.mark.parametrize("value", ["\uff19\uff18\uff17\uff16\uff15\uff14\uff13\uff12\uff11\uff10",
                                   "\u0669\u0668\u0667\u0666\u0665\u0664\u0663\u0662\u0661\u0660"])
def test_g_unicode_decimal_digits_full_width_and_arabic_indic(value: str):
    out = typed(value)
    assert only_zero_digits(out) and out.count("0") == 10


@pytest.mark.parametrize("value", ["9876 5432 10", "98 7654 3210", "9 8 7 6 5 4 3 2 1 0",
                                   "(98) 7654-3210", "+91 98765 43210"])
def test_g_any_grouping_counts(value: str):
    assert only_zero_digits(typed(value))


@pytest.mark.parametrize("value", ["Grade 9", "Room 4 / Floor 2", "Q4 2026", "Step 2 of 10",
                                   "v1.2.3", "Year 2026 - 2 terms", "1234567"])
def test_g_short_runs_are_unchanged(value: str):
    assert typed(value) == value


def test_g_the_value_is_still_at_most_the_fields_maxlength():
    f = text("note", role="textbox", maxlength=6)
    assert len(typed("98765/43210 and more words", f)) <= 6


# --- (h) the ISO-date exemption is for real calendar dates only ------------------------------
@pytest.mark.parametrize("value", ["2026-11-14", "2024-02-29", "due 1900-01-01 sharp",
                                   "2100-12-31"])
def test_h_a_valid_calendar_date_stays(value: str):
    assert typed(value) == value


@pytest.mark.parametrize("value", ["2026-13-40", "2025-02-29", "9123-45-67", "1234-56-78",
                                   "1899-01-01", "2101-01-01"])
def test_h_anything_else_of_that_shape_is_zeroed(value: str):
    out = typed(value)
    assert only_zero_digits(out) and "0" * 8 in out.replace("-", "")


# --- (i) URL forms ---------------------------------------------------------------------------
URLS = ["example.com/pay", "evil.io", "see evil.io now", "//example.com/x", "http://u:p@example.com",
        "http://u:p@example.com/x", "https://203.0.113.9/login", "203.0.113.9/login",
        "http://[2001:db8::1]/x", "[2001:db8::1]", "example%2Ecom", "example&#46;com/pay",
        "WWW.EXAMPLE.COM", "a.b.c.example.co.uk/path?q=1#f", "evil.io:8080/x"]


@pytest.mark.parametrize("value", URLS)
def test_i_every_url_form_ends_on_the_fake_host(value: str):
    out = typed(value)
    left = hosts(out or "") - {"autotester.invalid"}
    assert not left and "u:p" not in (out or ""), (value, out)
    assert out is None or "autotester.invalid" in out


@pytest.mark.parametrize("value", ["mailto:priya@gmail.com", "javascript:alert(1)",
                                   "data:text/html,<b>x</b>", "JavaScript:void(0)"])
def test_i_mailto_javascript_and_data_urls_are_never_a_working_link(value: str):
    out = typed(value) or ""
    assert not re.search(r"(?i)(javascript|data|mailto):\S", out)
    assert "gmail" not in out and "<" not in out


@pytest.mark.parametrize("value", ["v1.2.3", "3.5 GPA", "e.g.", "Dr. Singh", "resume.pdf",
                                   "photo.png", "notes.txt", "data.csv", "Version 2.0 released.",
                                   "I.e. this", "cv.docx"])
def test_i_versions_titles_and_file_names_are_not_rewritten(value: str):
    assert typed(value) == value


# --- (j) encoded markup ----------------------------------------------------------------------
MARKUP = ["&lt;script&gt;alert(1)&lt;/script&gt;", "&#60;img src=x&#62;", "&#x3c;b&#x3e;",
          "%3Cscript%3E", "<script>", "&amp;lt;b&amp;gt;", "a > b", "x \\u003cb\\u003e",
          "\\x3cb\\x3e", "\uff1cscript\uff1e", "&amp;amp;lt;b", "%253Cb%253E"]


@pytest.mark.parametrize("value", MARKUP)
def test_j_encoded_or_raw_markup_yields_the_rule_value(value: str):
    assert typed(value) == RULE


@pytest.mark.parametrize("value", ["R&D", "Tom & Jerry", "100%", "50% off & more", "AT&T",
                                   "Q&A session"])
def test_j_a_bare_ampersand_or_percent_is_unchanged(value: str):
    assert typed(value) == value


def test_j_the_other_guards_still_apply_after_the_rule_value():
    f = text("email", type="email")
    assert typed("&lt;b&gt;", f).endswith("@autotester.invalid")


# --- (h) a date stands alone: joined to another digit group, the whole run is judged ---------
@pytest.mark.parametrize("value", ["9876-2026-11-14", "98765 2026-11-14", "+91 2026-11-14",
                                   "2026-11-14 98765", "2026-11-14/98765", "2026-11-14,98765"])
def test_h_a_date_joined_to_another_digit_group_is_zeroed(value: str):
    out = typed(value)
    assert only_zero_digits(out) and "2026" not in out, (value, out)


@pytest.mark.parametrize("value", ["2026-11-14", "2026-11-14 2026-12-01", "2026-11-14 09:30",
                                   "2026-11-14 09:30:15", "DOB 2026-11-14, Grade 9",
                                   "2026-11-14T09:30"])
def test_h_a_date_beside_a_date_or_a_clock_time_is_unchanged(value: str):
    assert typed(value) == value


@pytest.mark.parametrize("value", ["15/08/2005", "15.08.2005", "15-08-2005", "08/15/2005"])
def test_h_a_dd_mm_yyyy_date_stays_zeroed_for_now(value: str):
    assert only_zero_digits(typed(value))  # the exemption is an open owner decision (HUMAN_GATE)


# --- (g) more separators: the groups on both sides hold 2 or more digits ----------------------
@pytest.mark.parametrize("sep", [",", ";", "|", "*", "\\", "x", "X"])
def test_g_more_separators_between_digit_groups(sep: str):
    assert only_zero_digits(typed(f"98765{sep}43210"))


@pytest.mark.parametrize("value", ["1,2,3,4,5,6,7,8", "Grade 9, Room 4", "10,000", "5,00,000",
                                   "3x4", "98765:43210", "Room 4x4 and 9;8;7;6;5;4;3;2"])
def test_g_more_separators_other_direction_is_unchanged(value: str):
    assert typed(value) == value


def test_g_two_digit_groups_on_both_sides_are_a_run():
    assert only_zero_digits(typed("98,76,54,32,10")) and only_zero_digits(typed("12x34x56x78"))


# --- (a) encoded addresses -------------------------------------------------------------------
ENCODED_MAIL = ["jane%40gmail.com", "jane\x40gmail.com", "jane@gmail.com", "jane&#64;gmail.com",
                "jane&#x40;gmail.com", "jane&commat;gmail.com", "jane＠gmail.com",
                "jane%2540gmail.com"]


@pytest.mark.parametrize("value", ENCODED_MAIL)
def test_a_an_encoded_address_is_typed_on_the_fake_domain(value: str):
    out = typed(value)
    assert out == "jane@autotester.invalid" and "gmail" not in out


@pytest.mark.parametrize("value", ENCODED_MAIL)
def test_a_an_encoded_address_in_an_email_field_too(value: str):
    out = typed(value, text("email", type="email"))
    assert out == "jane@autotester.invalid"


@pytest.mark.parametrize("value", ["R&D", "Tom &amp; Jerry", "100%", "50%25 off"])
def test_a_text_without_an_address_after_decoding_is_typed_unchanged(value: str):
    assert typed(value) == value


# --- (c) every typed value is at most 200 characters, and maxlength when smaller -------------
@pytest.mark.parametrize("maxlength,limit", [(None, 200), (1000, 200), (50, 50)])
def test_c_a_long_reply_is_capped(maxlength, limit: int):
    out = typed("a" * 500, text("note", role="textbox", maxlength=maxlength))
    assert len(out) == limit


def test_c_a_150_character_reply_without_maxlength_is_typed_whole():
    assert typed("b" * 150) == "b" * 150


def test_c_a_capped_email_still_ends_on_the_fake_domain():
    out = typed("x" * 400 + "@gmail.com", text("email", type="email"))
    assert out.endswith("@autotester.invalid") and len(out) <= 200
    assert typed("y" * 300 + "@gmail.com").count("gmail") == 0
    assert typed("x@gmail.com", text("email", type="email", maxlength=10)) is None


def test_c_a_free_text_address_cut_by_the_cap_is_never_left_on_another_domain():
    out = typed("z" * 190 + " mail jane@autotester.invalid and jane@gmail.com")
    assert "gmail" not in out and len(out) <= 200


# --- (i) international hosts ------------------------------------------------------------------
IDN = ["bücher.de/pay", "пример.рф",
       "xn--bcher-kva.de", "example。com", "еxample.com", "example．com/x",
       "example｡com", "see bücher.de now", "example.рф/x"]


@pytest.mark.parametrize("value", IDN)
def test_i_an_international_host_is_rewritten(value: str):
    out = typed(value)
    assert "autotester.invalid" in out
    left = re.sub(r"autotester\.invalid", "", out)
    assert not re.search(r"[\w\-]+[.。．｡][^\W\d_]{2,}", left), (value, out)


@pytest.mark.parametrize("value", ["Dr. Müller", "résumé.pdf", "v1.2.3",
                                   "café au lait"])
def test_i_international_text_that_is_not_a_host_is_unchanged(value: str):
    assert typed(value) == value


# --- (k) where they live ---------------------------------------------------------------------
SRC = Path(sg.__file__).parent


def test_k_the_module_is_small_has_a_one_job_docstring_and_values_stays_small():
    for name in ("synthetic_guards.py", "synthetic_values.py"):
        assert len((SRC / name).read_text(encoding="utf-8").splitlines()) <= 300, name
    assert (sg.__doc__ or "").lstrip().startswith(
        "The extra typed-value and outbound guards") and "One job" in sg.__doc__


def test_k_guard_value_calls_the_module_not_a_copy():
    src = (SRC / "synthetic_values.py").read_text(encoding="utf-8")
    assert "synthetic_guards" in src and "_zeros" not in src and "_DIGITS" not in src
    assert sv.guard_value(NOTE, "98765.43210") == "0000000000"
