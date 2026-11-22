"""The extra typed-value and outbound guards (X19(m)-(n), X20(g)-(j); D-137 item 4).

One job: the guard holes `synthetic_values.py` cannot hold under the 300-line cap. Two sides of
one wall. OUTBOUND (what the typed-value call may send): `mask_outbound` is `core.redact.mask_pii`
plus the six forms it misses (AT-1436), and `screen_label` keeps a per-record screen's title off
the wire. TYPED (what may be typed or recorded): `zero_digits`, `rewrite_hosts` and `has_markup`
close the digit, URL and encoded-markup gaps (AT-1449). Pure functions, no I/O, no new dependency;
`core.redact` is imported, never edited, so every other caller of `mask_pii` is unchanged."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Callable, Iterator
from datetime import date
from urllib.parse import unquote

from autotester.core.redact import mask_pii

FAKE_DOMAIN = "autotester.invalid"

# --- outbound: the six forms mask_pii misses (X19(m)) -------------------------------------------
_GAP = r"[ \t\u00a0]"
_BLANKS = re.compile(_GAP)
_SPACED_AT = re.compile(rf"([\w.+\-]{{1,64}}){_GAP}{{0,3}}@{_GAP}{{0,3}}"
                        rf"([\w\-]{{1,63}}(?:(?:{_GAP}\.{_GAP}|\.)[\w\-]{{1,63}})+)")
_SPACED = re.compile(rf"(?<![\w+])\d{{1,5}}(?:{_GAP}\d{{1,5}}){{2,6}}(?!\w)")  # 4-4-2, 2-4-4 ..
_SLASHED = re.compile(r"(?<![\w+])\d{1,6}(?:[/_]\d{1,6}){1,4}(?!\w)")  # 98765/43210, 98765_43210
_INTL_00 = re.compile(r"(?<![\w+])00(?:[ \t.\-]?\d){10,14}(?!\w)")  # 0091 98765 43210
_INTL_00_RESIDUE = re.compile(r"(?<![\w+])00\d{1,3}[ \t.\-]?<phone>")  # mask_pii took the tail


def _strip_format(text: str) -> str:
    """Form 3: drop zero-width and other format characters (Unicode category Cf)."""
    if text.isascii():
        return text
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def _unescape_entities(text: str) -> str:
    """Form 6: an at sign (or any character) written as an HTML entity."""
    return html.unescape(text) if "&" in text else text


def _join_spaced_at(text: str) -> str:
    """Form 5: `priya @ gmail.com`, `priya@ gmail . com` become `priya@gmail.com`."""
    if "@" not in text:
        return text
    return _SPACED_AT.sub(lambda m: m.group(1) + "@" + _BLANKS.sub("", m.group(2)), text)


def _digits_between(low: int, high: int) -> Callable[[re.Match[str]], str]:
    def repl(m: re.Match[str]) -> str:
        n = sum(c.isdigit() for c in m.group())
        return "<phone>" if low <= n <= high else m.group()
    return repl


def _mask_00(text: str) -> str:
    """Form 4: a number with the 00 international prefix, whole (the prefix is not left behind)."""
    return _INTL_00_RESIDUE.sub("<phone>", _INTL_00.sub("<phone>", text))


def _mask_slashed(text: str) -> str:
    """Form 2: digit groups joined by `/` or `_`, 10 to 15 digits in all."""
    return _SLASHED.sub(_digits_between(10, 15), text) if "/" in text or "_" in text else text


def _mask_spaced(text: str) -> str:
    """Form 1: a number split into space-separated groups (4-4-2, 2-4-4), 10 to 15 digits."""
    return _SPACED.sub(_digits_between(10, 15), text)


_NORMALISE = (_strip_format, _unescape_entities, _join_spaced_at)
_MASKS = (_mask_00, _mask_slashed, _mask_spaced)


def _found(text: str) -> int:
    return text.count("<email>") + text.count("<phone>")


def extra_mask(text: str) -> str:
    """`text` with the six forms of X19(m) masked as `<email>` / `<phone>`; text that holds none
    is returned untouched (so `Grade 9`, a date or `Step 2 of 10` never changes)."""
    work = text
    for step in _NORMALISE:
        work = step(work)
    hit = False
    for mask in _MASKS:
        new = mask(work)
        hit, work = hit or new != work, new
    out = mask_pii(work)
    return out if hit or _found(out) > _found(text) else text


def mask_outbound(text: str) -> str:
    """X19(m): `extra_mask(mask_pii(text))`, the mask every sent text is judged by."""
    return extra_mask(mask_pii(text))


# --- outbound: the per-record title rule (X19(n)) ----------------------------------------------
_NAME_LEAD = re.compile(r"(?:Edit|View|Profile|Details|Update)\s+")


def _is_name_word(word: str) -> bool:
    return word[:1].isupper() and all(c.isalpha() or c in "'\u2019-" for c in word)


def is_name_shaped(title: str) -> bool:
    """Two or more capitalised words of letters, apostrophes or hyphens, optionally led by
    Edit / View / Profile / Details / Update (`Priya Sharma`, `Edit Priya Sharma`)."""
    rest = title.strip()
    lead = _NAME_LEAD.match(rest)
    words = (rest[lead.end():] if lead else rest).split()
    return len(words) >= 2 and all(_is_name_word(w) for w in words)


def is_per_record(title: str, url_template: str) -> bool:
    """A record page: a `{id}` in the route pattern, or a person-name-shaped title."""
    return "{id}" in (url_template or "") or is_name_shaped(title or "")


def screen_label(title: str, url_template: str, scrub: Callable[[str], str]) -> str:
    """The screen text the call may send: the title, or on a per-record screen the route pattern
    instead; either one only when the outbound mask leaves it unchanged (else the empty string)."""
    shown = url_template if is_per_record(title, url_template) else title
    shown = shown or ""
    return shown if mask_outbound(scrub(shown)) == shown else ""


# --- typed: encoded markup (X20(j)) ------------------------------------------------------------
_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})")


def decode_all(text: str, rounds: int = 3) -> str:
    """`text` with HTML entities, percent-encoding and \\uXXXX / \\xNN escapes decoded, until
    stable and at most `rounds` times (a double-encoded `&amp;lt;` needs two)."""
    for _ in range(rounds):
        step = _ESCAPE.sub(lambda m: chr(int(m.group(1) or m.group(2), 16)),
                           unquote(html.unescape(text)))
        if step == text:
            break
        text = step
    return text


def has_markup(text: str) -> bool:
    """True when the value, once decoded, holds `<`, `>` or their full-width forms."""
    return any(c in decode_all(text) for c in "<>\uff1c\uff1e")


# --- typed: digit runs and real dates (X20(g)-(h)) ---------------------------------------------
_SEPARATORS = frozenset(".\u00b7/_()-\u2013\u2014\u2212")
_ISO_DATE = re.compile(r"\b([0-9]{4})-([0-9]{2})-([0-9]{2})\b")


def _is_separator(c: str) -> bool:
    return c in _SEPARATORS or c.isspace() or unicodedata.category(c) == "Cf"


def _digit_runs(text: str) -> Iterator[tuple[int, int, int]]:
    """(start, end, digit count) of each maximal run that starts and ends on a decimal digit
    (Unicode Nd) with only separators between."""
    i, n = 0, len(text)
    while i < n:
        if not text[i].isdecimal():
            i += 1
            continue
        j = last = i
        count = 0
        while j < n and (text[j].isdecimal() or _is_separator(text[j])):
            if text[j].isdecimal():
                last, count = j, count + 1
            j += 1
        yield i, last + 1, count
        i = last + 1


def _zero_segment(seg: str) -> str:
    out, pos = [], 0
    for start, end, count in _digit_runs(seg):
        if count >= 8:
            start -= 1 if start > pos and seg[start - 1] == "+" else 0
            out += [seg[pos:start], "0" * count]
            pos = end
    return "".join(out) + seg[pos:]


def _valid_date(m: re.Match[str]) -> bool:
    year, month, day = (int(g) for g in m.groups())
    try:
        date(year, month, day)
    except ValueError:
        return False
    return 1900 <= year <= 2100


def zero_digits(text: str) -> str:
    """Every run of 8+ digits, across the separators of X20(g) and in any Unicode digits, becomes
    as many zeros; a valid ISO calendar date (1900-2100) is the one exemption (X20(h))."""
    out, pos = [], 0
    for m in _ISO_DATE.finditer(text):
        if _valid_date(m):
            out += [_zero_segment(text[pos:m.start()]), m.group()]
            pos = m.end()
    return "".join(out) + _zero_segment(text[pos:])


# --- typed: URL forms (X20(i)) -----------------------------------------------------------------
_SCHEME_HOST = re.compile(r"(?:(\b[a-z][a-z0-9+.\-]{0,31}://)|\bwww\.)[^\s/?#]*", re.IGNORECASE)
_PROTO_REL = re.compile(r"(?<![\w:/])//[^\s/?#]+")
_NO_LINK = re.compile(r"(?<!\w)(?:mailto|javascript|vbscript|data|file):\S+", re.IGNORECASE)
_IPV6 = re.compile(r"\[[0-9a-f:.]*:[0-9a-f:.]*\](?::\d+)?", re.IGNORECASE)
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?!\w)")
_DOMAIN = re.compile(r"(?<![\w@.\-])[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.[a-z]{2,24}"  # linear: no
                     r"(?::\d+)?(?![\w\-@])", re.IGNORECASE)  # nested optional label group
_FILE_EXT = frozenset({"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "csv", "rtf",
                       "odt", "png", "jpg", "jpeg", "gif", "svg", "bmp", "webp", "tif", "tiff",
                       "heic"})


def _bare_domain(m: re.Match[str]) -> str:
    """A file name (`resume.pdf`) is not a host; every other dotted name is."""
    host = m.group().partition(":")[0]
    return m.group() if host.rpartition(".")[2].lower() in _FILE_EXT else FAKE_DOMAIN


def _rewrite(text: str) -> str:
    text = _NO_LINK.sub("", text)
    text = _SCHEME_HOST.sub(lambda m: (m.group(1) or "") + FAKE_DOMAIN, text)
    text = _PROTO_REL.sub("//" + FAKE_DOMAIN, text)
    text = _IPV4.sub(FAKE_DOMAIN, _IPV6.sub(FAKE_DOMAIN, text))
    return _DOMAIN.sub(_bare_domain, text)


def rewrite_hosts(text: str) -> str:
    """Every host in `text` becomes `autotester.invalid` (the path may stay): scheme://, www.,
    protocol-relative, userinfo, IPv4/IPv6, scheme-less domains, and these written encoded
    (`example%2Ecom`, `example&#46;com`). mailto:/javascript:/data: URLs are cut."""
    out = _rewrite(text)
    if "%" in text or "&" in text or "\\" in text:
        decoded = decode_all(text)
        if decoded != text and (alt := _rewrite(decoded)) != decoded:
            return alt
    return out
