"""The synthetic value generator (X10-b D-029; X19/X20 D-135): what the crawler types.

One job: produce the value to type into each field of a form, never a real person's
data. `synthetic_value` is the deterministic rule table (no provider, no randomness, no
clock) and the fallback. `form_values` asks the project's provider for realistic values,
ONE call per form (X19), then runs the guards on EVERY value, model or rule (X20): email
onto `autotester.invalid`, phone to the field's own value or zeros, `maxlength` caps.
It never raises: any provider failure gives the rule values for that whole form.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import TYPE_CHECKING

from autotester.core.redact import Redactor
from autotester.schema.screen_graph import FormField, SyntheticFormValues

if TYPE_CHECKING:
    from autotester.providers.base import Provider
    from autotester.schema.project import Project

_FAKE_DOMAIN = "autotester.invalid"
_WORD = "AutoTester"
_PROMPT = Path(__file__).parents[1] / "prompts" / "synthetic_form_values_v1.md"
_ZERO_PHONE = "0000000000"
_EMAIL = re.compile(r"([\w.%+\-]+)@([\w\-]+(?:\.[\w\-]+)*)")
_ADDRESSY = re.compile(r"[^\s@]+@[^\s@]*")
_PASSWORDY = re.compile(r"passw|pwd", re.IGNORECASE)
_PHONEY = re.compile(r"phone|mobile", re.IGNORECASE)


def _seed(*parts: str) -> int:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def synthetic_value(el_name: str, el_selector: str, role: str) -> str:
    """One deterministic fake value for one element.

    The field's own identity (name, selector, role) is the whole input, so the
    same field always yields the same value within a run and across runs —
    a typed crawl can be replayed and diffed (X12's determinism extends here).
    """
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


# --- field classification ---------------------------------------------------------
def _texts(f: FormField) -> list[str]:
    return [f.name, f.label, f.placeholder, *f.options]


def _is_password(f: FormField) -> bool:
    return f.type == "password" or bool(_PASSWORDY.search(f"{f.name} {f.label}"))


def _is_secretive(f: FormField) -> bool:
    return any("{{SECRET" in t for t in _texts(f))


def is_phone(f: FormField) -> bool:
    if f.role == "combobox":
        return False
    return f.type == "tel" or bool(_PHONEY.search(f"{f.name} {f.label}"))


def _is_email(f: FormField) -> bool:
    if f.role == "combobox":
        return False
    return f.type == "email" or any(k in f"{f.name} {f.label}".lower() for k in ("email", "e-mail"))


def _askable(f: FormField) -> bool:
    """Fields whose value the model writes: never a password, secret-bearing or phone field."""
    if _is_password(f) or _is_secretive(f) or is_phone(f):
        return False
    return bool(f.options) if f.role == "combobox" else True


def form_key(fields: list[FormField]) -> str:
    """Stable key of a form: sha256 of its field set (what X19(c) sends), not values or limits."""
    rows = [[f.name, f.label, f.placeholder, f.type, f.role, f.options] for f in fields]
    return hashlib.sha256(json.dumps(rows).encode("utf-8")).hexdigest()


# --- the guards (X20), run on every value about to be typed ------------------------
def _rewrite_emails(text: str) -> str:
    return _EMAIL.sub(lambda m: f"{m.group(1)}@{_FAKE_DOMAIN}", text)


def _cut_foreign_address(text: str) -> str:
    """Drop a trailing address that is not whole on the fake domain (a cap may cut one in half)."""
    for m in _ADDRESSY.finditer(text):
        domain = m.group().partition("@")[2].rstrip(".,;:!?)\"'").lower()
        if domain != _FAKE_DOMAIN:
            return text[: m.start()].rstrip()
    return text


def _guard_text(value: str, cap: int | None) -> str | None:
    out = _rewrite_emails(value)
    if cap is not None:
        out = out[:cap]
    out = _cut_foreign_address(out)
    return out if out.strip() else None


def _guard_email(value: str, cap: int | None) -> str | None:
    found = _EMAIL.search(value)
    local = found.group(1) if found else re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    local = local or "autotester"
    if cap is not None:
        local = local[: max(cap - len(_FAKE_DOMAIN) - 1, 0)]
    return f"{local}@{_FAKE_DOMAIN}" if local else None


def _guard_phone(f: FormField, cap: int | None) -> str | None:
    own = f.existing.strip()
    value = own if own and (cap is None or len(own) <= cap) else _ZERO_PHONE
    value = value if cap is None else value[:cap]
    return value or None


def guard_value(f: FormField, value: str) -> str | None:
    """The value to type into `f`, or None when the field must be skipped (X20(a)-(c)).

    A select's value (an option text, or "" for "pick the first") passes through; a password or
    secret-bearing field is never typed; a phone field gets its own value or zeros; an email
    field ends on `autotester.invalid`; everything is capped to `maxlength` without ever
    leaving a half-cut foreign address behind."""
    if f.role == "combobox":
        return value
    if _is_password(f) or _is_secretive(f):
        return None
    if is_phone(f):
        return _guard_phone(f, f.maxlength)
    if _is_email(f):
        return _guard_email(value, f.maxlength)
    return _guard_text(value, f.maxlength)


# --- the model call (X19): one per form, narrow payload, every failure a fallback ---
def _clip(text: str, n: int = 200) -> str:
    return text[:n]


def _payload(fields: list[FormField], asked: list[int], title: str) -> str:
    """The JSON the model sees: per field only name, label, placeholder, type, role, options."""
    rows = []
    for i in asked:
        f = fields[i]
        row: dict[str, object] = {"index": i}
        for key in ("name", "label", "placeholder", "type", "role"):
            if text := getattr(f, key):
                row[key] = _clip(text)
        if f.options:
            row["options"] = [_clip(o, 100) for o in f.options[:50]]
        rows.append(row)
    return json.dumps({"screen_title": _clip(title), "fields": rows}, ensure_ascii=True)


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
            got[i] = value if value in fields[i].options else ""
        elif not value.strip():
            return None
    return got


def _ask(provider: Provider, redactor: Redactor | None, fields: list[FormField],
         asked: list[int], title: str) -> dict[int, str] | None:
    """One provider.act for the form; None on a redactor trip, an error or an invalid reply."""
    try:
        body = _PROMPT.read_text(encoding="utf-8")
        prompt = body + "\nFORM_JSON\n" + _payload(fields, asked, title)
        (redactor or Redactor({})).assert_clean(prompt)
    except Exception:
        return None
    try:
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
    if any(fields[i].role != "combobox" and not row[i].strip() for i in asked):
        return None
    return {i: row[i] for i in asked}


def form_values(fields: list[FormField], *, screen_title: str = "",
                provider: Provider | None = None, redactor: Redactor | None = None,
                cache: dict[str, list[str]] | None = None) -> list[str | None]:
    """The values to type into one form, aligned with `fields`; None marks a field to skip.

    At most one `provider.act` call for the whole form (none with no provider, no askable
    field, or a cache hit on `form_key`). A provider that raises, times out or answers invalid,
    or a redactor that trips, gives the rule table's values for the whole form. `cache` maps
    `form_key` to the RAW per-field values (pre-guard), so the guards always run on the
    field's own limits; a failed call is never cached. Never raises for a provider reason."""
    raw = [synthetic_value(f.name, f.selector, f.role) for f in fields]
    asked = [i for i, f in enumerate(fields) if _askable(f)]
    if provider is not None and asked:
        key = form_key(fields)
        got = _cached(cache, key, fields, asked)
        if got is None:
            got = _ask(provider, redactor, fields, asked, screen_title)
            if got is not None and cache is not None:
                cache[key] = [got.get(i, "") for i in range(len(fields))]
        for i, v in (got or {}).items():
            raw[i] = v
    return [guard_value(f, v) for f, v in zip(fields, raw, strict=True)]

def values_provider(project: Project) -> Provider | None:
    """The provider both crawl entry points hand `run_crawl` (X19(a), D-135: "the project's
    model provider ... each run uses its own provider chain"): the project's `agent` role from
    the one factory, or None when it cannot serve a call. None leaves the crawl on the rule
    table, so a missing key or a bad provider spec never stops or refuses a crawl."""
    from autotester import providers
    from autotester.providers.base import ProviderError

    try:
        provider = providers.for_role(project, "agent")
    except ProviderError:
        return None
    return None if providers.why_unavailable(provider) else provider
