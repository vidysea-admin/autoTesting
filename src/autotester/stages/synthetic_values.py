"""The synthetic value generator (X10-b D-029; X19/X20 D-135): what the crawler types.

One job: produce the value to type into each field of a form, never a real person's data.
`synthetic_value` is the deterministic rule table and the fallback. `form_values` asks the
project's provider for realistic values, ONE call per form (X19), sending only text the mask
leaves unchanged (X19(g)-(k)), then runs the guards on EVERY value (X20). It never raises."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from autotester.core.redact import Redactor, mask_name_value
from autotester.providers.attempts import attempt_budget
from autotester.schema.screen_graph import FormField, SyntheticFormValues
from autotester.stages import synthetic_guards as guards

if TYPE_CHECKING:
    from autotester.providers.base import Provider
    from autotester.schema.project import Project

_FAKE_DOMAIN = guards.FAKE_DOMAIN
_WORD = "AutoTester"
_PROMPT = Path(__file__).parents[1] / "prompts" / "synthetic_form_values_v1.md"
_ZERO_PHONE = "0000000000"
_EMAIL = re.compile(r"([\w.%+\-]+)@([\w\-]+(?:\.[\w\-]+)*)")
_ADDRESSY = re.compile(r"[^\s@]+@[^\s@]*")
_PASSWORDY = re.compile(r"passw|pwd", re.IGNORECASE)
_PHONEY = re.compile(r"phone|mobile|whatsapp|\btel\b|\bcell\b|contact[\s_.\-]*(?:no|number)\b",
                     re.IGNORECASE)
_PERSON = re.compile(r"(?<![a-z0-9])(?:student|counsell?or|applicant|candidate|parent|guardian|"
                     r"teacher|user|member|lead|assign|owner)", re.IGNORECASE)
ASK_BUDGET_S = 20.0
MAX_OPTIONS = 20


def _seed(*parts: str) -> int:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def synthetic_value(el_name: str, el_selector: str, role: str) -> str:
    """One deterministic fake value for one element: its name, selector and role are the whole
    input, so a typed crawl can be replayed and diffed (X12)."""
    label = f"{el_name} {el_selector}".lower()
    n = _seed(el_name, el_selector, role)
    if role == "combobox":
        # The caller selects a real option; this value is only a fallback.
        return ""
    if any(k in label for k in ("email", "mail")):
        return f"autotester-{n}@{_FAKE_DOMAIN}"
    if any(k in label for k in ("search", "query", "filter", "find", "keyword")):
        return f"{_WORD} search {n % 1000}"
    if any(k in label for k in ("date", "day", "dob", "birth")):
        return "2026-01-01"
    if any(k in label for k in ("number", "num", "count", "age", "phone",
                                "mobile", "phone_no", "pin", "zip")):
        return str(1000 + n % 9000)
    if any(k in label for k in ("url", "link", "website", "site")):
        return f"https://{_FAKE_DOMAIN}/{n % 1000}"
    if any(k in label for k in ("name", "title", "college", "university", "school",
                                "institute", "organization", "company")):
        return f"{_WORD} College {n % 1000}"
    if any(k in label for k in ("city", "town", "state", "country", "location",
                                "address")):
        return f"{_WORD} City"
    if any(k in label for k in ("comment", "message", "note", "feedback", "description",
                                "remark", "reason")):
        return f"{_WORD} automated check {n % 1000}."
    return f"{_WORD}-{n % 100000}"


def _is_password(f: FormField) -> bool:
    return f.type == "password" or bool(_PASSWORDY.search(f"{f.name} {f.label}"))


def _is_secretive(f: FormField) -> bool:
    return any("{{SECRET" in t for t in (f.name, f.label, f.placeholder, *f.options))


def is_phone(f: FormField) -> bool:
    if f.role == "combobox":
        return False
    return f.type == "tel" or bool(_PHONEY.search(f"{f.name} {f.label} {f.placeholder}"))


def _is_email(f: FormField) -> bool:
    if f.role == "combobox":
        return False
    return f.type == "email" or any(k in f"{f.name} {f.label}".lower() for k in ("email", "e-mail"))


def _askable(f: FormField) -> bool:
    """Fields whose value the model writes: never a password, secret-bearing or phone field."""
    if _is_password(f) or _is_secretive(f) or is_phone(f):
        return False
    return bool(f.options) if f.role == "combobox" else True


def _sendable(f: FormField, scrub: Callable[[str], str]) -> bool:
    """X19(j)/(k): False when the field's name or label changes under the mask (it takes its rule
    value), or a select has a changing option, over MAX_OPTIONS, or a person name or label. A name
    or label that `scrub` itself changes stays: `_payload` then refuses the whole form."""
    try:
        own = (f.name, f.label)
        if any(scrub(t) == t and guards.mask_outbound(t) != t for t in own):
            return False
        return f.role != "combobox" or (
            len(f.options) <= MAX_OPTIONS
            and all(guards.mask_outbound(scrub(o)) == o for o in f.options)
            and not any(_PERSON.search(t) or mask_name_value(t, "Aa") == "<name>" for t in own))
    except Exception:
        return False


def form_key(fields: list[FormField]) -> str:
    """Stable key of a form: sha256 of its field set (what X19(c) sends), not values or limits."""
    rows = [[f.name, f.label, f.placeholder, f.type, f.role, f.options] for f in fields]
    return hashlib.sha256(json.dumps(rows).encode("utf-8")).hexdigest()


def _rewrite_emails(text: str) -> str:
    return _EMAIL.sub(lambda m: f"{m.group(1)}@{_FAKE_DOMAIN}", text)


def _cut_foreign_address(text: str) -> str:
    """Drop a trailing address that is not whole on the fake domain (a cap may cut one in half)."""
    for m in _ADDRESSY.finditer(text):
        domain = m.group().partition("@")[2].rstrip(".,;:!?)\"'").lower()
        if domain != _FAKE_DOMAIN:
            return text[: m.start()].rstrip()
    return text


def _guard_text(f: FormField, value: str, cap: int) -> str | None:
    if guards.has_markup(value):  # markup, raw or encoded, is never typed: the field's rule value
        value = synthetic_value(f.name, f.selector, f.role)
    out = _rewrite_emails(guards.zero_digits(guards.rewrite_hosts(value)))  # hosts, then digits
    out = _cut_foreign_address(out[:cap])
    return out if out.strip() else None


def _guard_email(value: str, cap: int) -> str | None:
    found = _EMAIL.search(value)
    local = found.group(1) if found else re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    local = (local or "autotester")[: max(cap - len(_FAKE_DOMAIN) - 1, 0)]
    return f"{local}@{_FAKE_DOMAIN}" if local else None


def _guard_phone(f: FormField, cap: int) -> str | None:
    own = f.existing.strip()
    return (own if own and len(own) <= cap else _ZERO_PHONE)[:cap] or None


def _guard(f: FormField, value: str) -> str | None:
    cap = guards.cap_for(f.maxlength)  # the field's maxlength, at most 200 (X20(c))
    if f.role == "combobox":
        return value
    if _is_password(f) or _is_secretive(f):
        return None
    if is_phone(f):
        return _guard_phone(f, cap)
    value = guards.decode_address(value)  # an encoded real address is never typed (X20(a))
    return _guard_email(value, cap) if _is_email(f) else _guard_text(f, value, cap)


def guard_value(f: FormField, value: str) -> str | None:
    """The value to type into `f`, or None to skip it (X20): a select's value passes through;
    password and secret fields are never typed; phone, email and free text each have a guard.
    LAST, on the final string: a value holding `{{` is never typed (X20(l)), the rule value is."""
    out = _guard(f, value)
    if out is None or "{{" not in out:
        return out
    rule = _guard(f, synthetic_value(f.name, f.selector, f.role))
    return None if rule is None or "{{" in rule else rule


def _payload(fields: list[FormField], asked: list[int], title: str,
             scrub: Callable[[str], str], url_template: str = "") -> str | None:
    """The JSON the model sees; None when a field's own text carries a secret. A title or
    placeholder the mask would change goes as empty (X19(h)/(i))."""
    rows: list[dict[str, object]] = []
    for i in asked:
        f = fields[i]
        row: dict[str, object] = {"index": i}
        for key in ("name", "label", "placeholder", "type", "role"):
            if text := getattr(f, key):
                if scrub(text) != text:
                    return None
                if guards.mask_outbound(text) == text:
                    row[key] = text[:200]
        if f.options:
            row["options"] = [o[:100] for o in f.options]
        rows.append(row)
    shown = guards.screen_label(title, url_template, scrub)[:200]
    body = {"screen_title": shown, "fields": rows}
    return json.dumps(body, ensure_ascii=True)


def _scrubber(redactor: Redactor | None) -> Callable[[str], str]:
    return getattr(redactor or Redactor({}), "scrub", str)  # a stub gate without `scrub`: as is


def _pick(f: FormField, value: str) -> str:  # a select's value: an option text, else "" (first)
    return value if value in f.options else ""


def _checked(reply: SyntheticFormValues, fields: list[FormField],
             asked: list[int]) -> dict[int, str] | None:
    """The reply's values by field index, or None when it is not a valid answer for this form."""
    got: dict[int, str] = {}
    for item in reply.values:
        if item.index not in asked or item.index in got:
            return None
        got[item.index] = item.value
    for i in asked:
        value = got.get(i, "")
        if fields[i].role == "combobox":
            got[i] = _pick(fields[i], value)
        elif not value.strip():
            return None
    return got


def _ask(provider: Provider, redactor: Redactor | None, fields: list[FormField],
         asked: list[int], title: str, route: str, budget_s: float) -> dict[int, str] | None:
    """One provider.act for the form in a time budget; None on a trip, error or invalid reply."""
    try:
        red = redactor or Redactor({})
        payload = _payload(fields, asked, title, _scrubber(redactor), route)
        if payload is None:
            return None
        prompt = _PROMPT.read_text(encoding="utf-8") + "\nFORM_JSON\n" + payload
        red.assert_clean(prompt)
    except Exception:
        return None
    try:
        with attempt_budget(2, wall_clock_s=budget_s):
            raw = provider.act(prompt, schema=SyntheticFormValues, prompt_file=_PROMPT.name)
        data = raw.model_dump() if hasattr(raw, "model_dump") else raw
        return _checked(SyntheticFormValues.model_validate(data), fields, asked)
    except Exception:
        return None


def _cached(cache: dict[str, list[str]] | None, key: str, fields: list[FormField],
            asked: list[int]) -> dict[int, str] | None:
    row = cache.get(key) if cache is not None else None
    if not isinstance(row, list) or len(row) != len(fields):
        return None
    if any(not isinstance(v, str) or "{{" in v for v in row):  # X20(l): never typed, so a miss
        return None
    if any(fields[i].role != "combobox" and not row[i].strip() for i in asked):
        return None
    return {i: _pick(fields[i], row[i]) if fields[i].role == "combobox" else row[i] for i in asked}


def form_values(fields: list[FormField], *, screen_title: str = "", url_template: str = "",
                provider: Provider | None = None, redactor: Redactor | None = None,
                cache: dict[str, list[str]] | None = None,
                budget_s: float = ASK_BUDGET_S) -> list[str | None]:
    """The values to type into one form, aligned with `fields`; None marks a field to skip.

    At most one `provider.act` call per form, within `budget_s` (none with no provider, nothing
    to ask, or a cache hit); any failure gives the rule values for the whole form. `cache` maps
    `form_key` to the RAW values; the guards always run again; a failed call is never cached.
    `url_template` is the screen's route pattern: sent in place of the title on a per-record screen
    (X19(n))."""
    raw = [synthetic_value(f.name, f.selector, f.role) for f in fields]
    scrub = _scrubber(redactor)
    asked = [i for i, f in enumerate(fields) if _askable(f) and _sendable(f, scrub)]
    if provider is not None and asked:
        key = form_key(fields)
        got = _cached(cache, key, fields, asked)
        if got is None:
            got = _ask(provider, redactor, fields, asked, screen_title, url_template, budget_s)
            got = got and {i: raw[i] if "{{" in v else v for i, v in got.items()}  # X20(l)
            if got is not None and cache is not None:
                cache[key] = [got.get(i, "") for i in range(len(fields))]
        for i, v in (got or {}).items():
            raw[i] = v
    return [guard_value(f, v) for f, v in zip(fields, raw, strict=True)]


def values_provider(project: Project) -> Provider | None:
    """The provider both crawl entry points give `run_crawl` (X19(a)): the `agent` role, or None."""
    from autotester import providers
    from autotester.providers.base import ProviderError

    try:
        provider = providers.for_role(project, "agent")
    except ProviderError:
        return None
    return None if providers.why_unavailable(provider) else provider
