"""Secret redaction. Every log line and stored artifact passes through here.

The rule this module exists to enforce: a secret VALUE must never reach a model
prompt, a log file, or an artifact on disk. Only placeholders travel.

Folding internals (Unicode normalisation, homoglyphs, encoded/reversed
spellings) live in `core.redact_fold` -- split out so this file stays under
the C2 line cap; every name anything outside this pair imports is re-exported
here unchanged, so `from autotester.core.redact import ...` keeps working.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from autotester.core.redact_escaped import (
    escaped_spans,
    mask_encoded_emails,
    mask_encoded_phones,
    mask_spans,
    scrub_url_credentials,
    scrub_url_credentials_obj,
)
from autotester.core.redact_fold import (
    ASCII_CONFUSABLES,
    BIDI_OVERRIDES,
    MIN_FOLDED_LEN,
    _contains_folded_secret,
    fold_credential,
)
from autotester.core.redact_pii_forms import mask_labels, mask_name_fields, normalize_email_forms

__all__ = [
    "ASCII_CONFUSABLES",
    "BIDI_OVERRIDES",
    "MASK",
    "MIN_FOLDED_LEN",
    "PLACEHOLDER_RE",
    "Redactor",
    "assert_no_raw_secrets",
    "fold_credential",
    "has_placeholder",
    "mask_name_value",
    "mask_pii",
    "mask_pii_keep_labels",
    "mask_pii_obj",
    "placeholder_keys",
    "scrub_url_credentials",
    "scrub_url_credentials_obj",
]

MASK = "[REDACTED]"
# F9: a secret echoed in ANOTHER case is masked too, but only for values long enough that an
# ordinary word cannot be one: CI_MIN_LEN with a non-letter in it, or CI_MIN_LETTERS letters only.
CI_MIN_LEN, CI_MIN_LETTERS = 8, 8  # letters-only floor 12 -> 8 (Umesh 2026-10-29)
PLACEHOLDER_RE = re.compile(r"\{\{SECRET:([A-Z0-9_]+)\}\}")

# AT-780: heuristic masks for personal data that is NOT a declared secret. They are guesses,
# so they only ever turn a value into a stable placeholder ("<email>", "<phone>", "<name>").
# Emails are found by scanning outward from each "@" (linear; a regex over a long unspaced run
# with no "@" is quadratic). Local parts and hosts are Unicode-aware, so IDN addresses count.
_LOCAL_STOP = frozenset("<>()[]{},;:\"\\/|=&?#`@")
_HOST_STOP = _LOCAL_STOP | {"'"}
_HOST_TRAIL = ".-_!"
_PHONE_RES = (  # intl (+CC ..), Indian mobile (grouped), 10 digits, US, Indian STD landline
    re.compile(r"(?<![\w+])\(?\+\d{1,3}(?:[\s().-]*\d){7,14}(?!\w)"),
    re.compile(r"(?<![\w+])(?:\(?\+?91\)?[\s.-]*|0[\s.-]?)?\(?[6-9](?:\d{4}\)?[\s.-]\d{5}|"
               r"\d{2}[\s.-]\d{3}[\s.-]\d{4}|\d{3}[\s.-]\d{3}[\s.-]\d{3}|\d(?:[\s.-]\d{2}){4})(?!\w)"),
    re.compile(r"(?<![\w+])(?:0|91)?\d{10}(?!\w)"),
    re.compile(r"(?<![\w+])\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\w)"),
    re.compile(r"(?<![\w+])\(?0\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\w)"),
)
_DEV = r"ऀ-ॿ"  # Devanagari block: its vowel signs are not \w, so \b misreads them
_ORG = (r"user|file|course|program(?:me)?|university|college|school|institution|institute|company|"
        r"organi[sz]ation|project|team|city|state|country|branch|subject|degree|board|module|"
        r"folder|tag|role|domain|host|display|screen|campaign|event|test|report|group|class|"
        r"product|bank|business|plan|partner|service|scholarship|template|agreement|brand|"
        r"department|exam|venue|location|portal|package|category|title")
_NAME_WORD = re.compile(  # name, surname, fname/lname/mname, nombre, Hindi naam
    rf"(?<![\w{_DEV}])(?:name|surname|[fml]name|fullname|nombre|नाम)(?![\w{_DEV}])",
    re.I)
_NOT_PERSON_NAME = re.compile(  # "<org> name", "name of <org>"; Hindi university/college/course/..
    rf"\b(?:{_ORG})[\s-]*name\b|\bname[\s-]*of[\s-]*(?:the[\s-]*)?(?:{_ORG})\b|"
    r"विश्वविद्यालय|"
    r"कॉलेज|पाठ्यक्रम|"
    r"कोर्स|स्कूल|बैंक|"
    r"कंपनी", re.I)
_PERSON_ROLE = re.compile(  # English roles; Hindi pita, mata, chhatra, abhibhavak
    r"\b(?:student|parent|guardian|father|mother|dad|daddy|mom|mum|mummy|papa|mama|applicant|"
    r"candidate|spouse|nominee|referee|counsell?or|child)\b|"
    rf"(?<![\w{_DEV}])(?:पिता|माता|छात्र|"
    rf"अभिभावक)(?![\w{_DEV}])", re.I)
_NOT_A_NAME_FIELD = re.compile(
    r"\b(?:id|number|no|e-?mail|phone|mobile|contact|class|grade|year|count|search|filter|list|"
    r"status|age|dob|birth|address|select|password|country|course|type|program(?:me)?|university|"
    r"college|school|dashboard|consent|checkbox|tab|menu|link|button|bank|business|plan|intake|"
    r"degree|level|portal)\b", re.I)


def _ci_eligible(value: str) -> bool:
    """True when `value` is long enough to be matched case-insensitively without masking words."""
    need = CI_MIN_LETTERS if value.isalpha() else CI_MIN_LEN
    return len(value) >= need


class Redactor:
    """Replaces known secret values with `[REDACTED]` anywhere they appear.

    Construct once per run from the loaded environment, then pass every string
    that is about to be logged, prompted, or persisted through `scrub`.

    There is deliberately no minimum length: these are known-exact declared
    values, not heuristic guesses. A three-character password is a bad
    password, but leaking it is still a leak (checker finding AT-002). Only the
    additional other-case match is guarded by length (`_ci_eligible`).
    """

    def __init__(self, secrets: dict[str, str]) -> None:
        # Longest first, so a value that contains another is masked whole.
        self._values = sorted((v for v in secrets.values() if v), key=len, reverse=True)
        self._keys_by_value = {v: k for k, v in secrets.items()}
        self._pairs = [(v, self._keys_by_value.get(v, "")) for v in self._values]
        # (raw_value, folded_value) pairs, kept together so the widened check
        # can search for the RAW value's exact encodings (AT-352 cycle 2 --
        # base64/hex output is case/punctuation-significant and must not be
        # folded) as well as its folded form, without recomputing either.
        # AT-352 cycle 3: NOT pre-filtered by MIN_FOLDED_LEN here any more --
        # a checker found this filter starved the exact-encoding search of
        # every secret whose FOLDED form fell under the floor, even though
        # that search is exact, not heuristic. `_contains_folded_secret`
        # applies the right floor to each half itself (see its docstring).
        self._widened = [(v, fold_credential(v)) for v in self._values]
        self._ci = [(re.compile(re.escape(v), re.I), self._mask_for(v))
                    for v in self._values if _ci_eligible(v)]

    def _mask_for(self, value: str) -> str:
        key = self._keys_by_value.get(value, "")
        return f"{MASK}:{key}" if key else MASK

    def scrub(self, text: str) -> str:
        """Return `text` with every known secret value masked (also in another case, F9)."""
        for value in self._values:
            if value in text:
                text = text.replace(value, self._mask_for(value))
        for pattern, mask in self._ci:
            text = pattern.sub(lambda _m, mask=mask: mask, text)
        # AT-939: percent (x2), HTML-entity and plus spellings, found in decoded views
        return mask_spans(text, escaped_spans(text, self._pairs), MASK)

    def scrub_obj(self, obj: Any) -> Any:
        """Recursively scrub strings inside dicts, lists, and tuples."""
        if isinstance(obj, str):
            return self.scrub(obj)
        if isinstance(obj, dict):
            return {k: self.scrub_obj(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return type(obj)(self.scrub_obj(v) for v in obj)
        return obj

    def is_clean(self, text: str) -> bool:
        """True when no known secret value appears in `text`, byte for byte."""
        return not any(value in text for value in self._values)

    def contains_folded(self, text: str) -> bool:
        """True when a secret appears in `text` once both sides are folded
        (AT-339), including through an encoded or reversed spelling (AT-352)
        such as base64, hex, HTML entities, double percent-encoding, or plain
        reversal -- see `redact_fold._contains_folded_secret`. Deliberately
        separate from `is_clean`, and NOT used by `scrub`: you cannot mask a
        transform, because the literal bytes are not there to replace. This
        answers the guard's question -- "could a reader recover a credential
        from what we are about to store?" -- which is a different question
        from redaction's."""
        return _contains_folded_secret(text, self._widened)

    def assert_clean(self, text: str) -> None:
        """Hard gate: raise if a known secret value survives in `text` even
        after `scrub` (D-041 RT6) -- the last check before something is
        persisted. Reuses this Redactor's own loaded values, so a caller
        never has to hold the raw secrets separately just to gate on them."""
        assert_no_raw_secrets(text, self._values)


def _mask_emails(text: str) -> str:
    """`<email>` for every local@host: widen left and right from each "@" -- linear in len(text)."""
    at, n, pos, out = text.find("@"), len(text), 0, []
    while at != -1:
        lo, hi = at, at + 1
        while lo > pos and not text[lo - 1].isspace() and text[lo - 1] not in _LOCAL_STOP:
            lo -= 1
        while hi < n and not text[hi].isspace() and text[hi] not in _HOST_STOP:
            hi += 1
        while hi > at + 1 and text[hi - 1] in _HOST_TRAIL:
            hi -= 1
        if lo < at < hi - 1 and text[at + 1].isalnum():
            out += (text[pos:lo], "<email>")
            pos = hi
        at = text.find("@", max(hi, at + 1))
    return "".join(out) + text[pos:] if out else text


def mask_pii(text: str) -> str:
    """Replace email addresses and phone numbers in `text` with `<email>` / `<phone>`.

    Free text is never searched for names (too guessy); a person name is only masked where a
    field label says so -- see `mask_name_value`. Pure and idempotent, so output stays
    deterministic (RC11). A bare 10-digit run is treated as a phone number."""
    text = mask_encoded_emails(text)  # AT-830: urlencoded `%40` / `%2B`
    text = mask_encoded_phones(text)
    text = mask_name_fields(normalize_email_forms(text), mask_name_value)
    text = _mask_emails(text)
    for pattern in _PHONE_RES:
        text = pattern.sub("<phone>", text)
    return text


def mask_pii_keep_labels(text: str) -> str:
    """`mask_pii` that keeps a `[name="UI label"]` selector's label (PII inside it still masked)."""
    return mask_labels(text, mask_pii)


def mask_pii_obj(obj: Any) -> Any:
    """`mask_pii` over every string inside dicts, lists and tuples."""
    if isinstance(obj, str):
        return mask_pii(obj)
    if isinstance(obj, dict):
        return {k: mask_pii_obj(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(mask_pii_obj(v) for v in obj)
    return obj


def mask_name_value(label: str, value: str | None) -> str | None:
    """`<name>` when `label` names a person's name field and `value` is a word-like value.

    A label counts when it says "name" (not course/file/university/... name) or names a person
    role (student, parent, guardian, ...) without an id/number/email-style qualifier. A value
    with no letters, or an existing secret placeholder or mask, is returned unchanged."""
    if not value or not any(ch.isalpha() for ch in value):
        return value
    if has_placeholder(value) or MASK in value:
        return value
    label = re.sub(r"([a-z])([A-Z])", r"\1 \2", label).replace("_", " ")  # first_name, firstName
    named = bool(_NAME_WORD.search(label)) and not _NOT_PERSON_NAME.search(label)
    roled = bool(_PERSON_ROLE.search(label)) and not _NOT_A_NAME_FIELD.search(label)
    return "<name>" if named or roled else value


def placeholder_keys(text: str) -> list[str]:
    """Secret keys referenced as `{{SECRET:KEY}}` inside `text`."""
    return PLACEHOLDER_RE.findall(text)


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.search(text))


def assert_no_raw_secrets(text: str, secrets: Iterable[str]) -> None:
    """Raise if a raw secret value is present, or if `text` carries one in a
    folded, encoded, or reversed spelling (AT-347). Used as a hard gate before
    prompting -- this is the ONE gate a folded credential reached unnoticed
    (`browser/secrets.py::guard_prompt`'s only caller path): the UI intake
    door already folds via `Redactor.contains_folded`, this door did not.

    The exact check is floorless: any non-empty declared value counts,
    regardless of length (AT-002). The widened check (fold-based AND
    exact-encoding) applies its floors the same way `Redactor` does --
    inside `_contains_folded_secret`, not here (AT-352 cycle 3) -- so a short
    secret's FOLDED form does not start refusing ordinary text that merely
    contains its letters, while its exact base64/base32/hex encodings still
    get searched for down to a shorter raw-length floor.

    Known encoding-coverage boundary (AT-607, disclosed rather than fixed --
    tests/test_redact_encoding_coverage.py pins both): a declared secret of
    7 or fewer raw characters gets NO base64/base32/hex protection at all --
    `MIN_FOLDED_LEN` (redact_fold.py) gates the exact-encoding search on the
    RAW value's length, by design (AT-352 cycle 3), not a bug in this gate.
    Separately, an EXACTLY-8-character secret still misses one specific
    spelling: base32 at byte-alignment offset 1 (mod 5). At that offset,
    `redact_encodings._alignment_needles`' padded byte stream splits into
    exactly two 5-byte groups, and its group-drop is coarse by design (an
    entire group is discarded once ANY of its bytes are unknown, even though
    only 1-2 of its 8 characters are actually affected) -- for an 8-byte
    secret both groups are edges, so both are dropped and no needle survives.
    Secrets of 9+ raw characters have no known misses (checker probe,
    qa/verdicts/at347-352-356-redact-fold.md cycle 3, AT-607).
    """
    values = [v for v in secrets if v]
    for value in values:
        if value in text:
            raise ValueError("refusing to proceed: raw secret value present in payload")
    widened = [(v, fold_credential(v)) for v in values]
    if _contains_folded_secret(text, widened):
        raise ValueError(
            "refusing to proceed: raw secret value present in payload "
            "(folded/encoded/reversed match)"
        )
