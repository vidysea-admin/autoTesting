"""The extra typed-value and outbound guards (X19(m)-(n), X20(a)-(j); D-137 item 4).

One job: the guards `synthetic_values.py` cannot hold under its 300-line cap. OUTBOUND (what the
call may send): `mask_outbound` is `core.redact.mask_pii` plus the six forms it misses (AT-1436),
and `screen_label` keeps a per-record screen's title off the wire. TYPED (what may be typed):
digit, URL, address and markup guards (AT-1449). Pure functions, no I/O; `core.redact` is imported,
never edited, so every other caller of `mask_pii` is unchanged."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Callable
from datetime import date
from urllib.parse import unquote, urlsplit, urlunsplit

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
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def _unescape_entities(text: str) -> str:
    """Form 6: an at sign (or any character) written as an HTML entity."""
    return html.unescape(text) if "&" in text else text


def _join_spaced_at(text: str) -> str:
    """Form 5: `priya @ gmail.com`, `priya@ gmail . com` become `priya@gmail.com`."""
    if "@" not in text:
        return text
    return _SPACED_AT.sub(lambda m: m.group(1) + "@" + _BLANKS.sub("", m.group(2)), text)


def _mask_00(text: str) -> str:
    """Form 4: a number with the 00 international prefix, whole (the prefix is not left behind)."""
    return _INTL_00_RESIDUE.sub("<phone>", _INTL_00.sub("<phone>", text))


def _numbers(groups: re.Pattern[str]) -> Callable[[str], str]:
    """A mask for digit groups of `groups`' shape that total 10 to 15 digits."""
    def mask(text: str) -> str:
        return groups.sub(lambda m: "<phone>" if 10 <= sum(map(str.isdigit, m.group())) <= 15
                          else m.group(), text)
    return mask


_mask_slashed = _numbers(_SLASHED)  # form 2: groups joined by `/` or `_`
_mask_spaced = _numbers(_SPACED)  # form 1: space-separated groups (4-4-2, 2-4-4)
_NORMALISE = (_strip_format, _unescape_entities, _join_spaced_at)
_MASKS = (_mask_00, _mask_slashed, _mask_spaced)
_MARKS = ("<email>", "<phone>")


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
    return out if hit or sum(map(out.count, _MARKS)) > sum(map(text.count, _MARKS)) else text


def mask_outbound(text: str) -> str:
    """X19(m): `extra_mask(mask_pii(text))`, the mask every sent text is judged by."""
    return extra_mask(mask_pii(text))


# --- outbound: the per-record title rule (X19(n)) ----------------------------------------------
_NAME_LEAD = re.compile(r"(?:(?:Edit|View|Profile|Details|Update)\s+|"  # `Edit `, or one
                        r"[^\W\d_a-z][^\W\d_]*\s*[:|\-\u2013]\s*)")  # capitalised word: `Student: `
_WORD = re.compile(r"[^\W\d_]{2,}")  # a word of a segment or a title: two or more letters
_JOINED = re.compile(r"[^\W_][-_.][^\W_]")  # a `-`, `_` or `.` between two letters or digits


def _unlead(title: str) -> str:
    t = title.strip()
    return t[m.end():] if (m := _NAME_LEAD.match(t)) else t


def is_name_shaped(title: str) -> bool:
    """Two or more capitalised words (letters, apostrophes, hyphens), after an optional lead of
    Edit/View/Profile/Details/Update or one capitalised word and `:`, `-`, en dash or `|`."""
    words = _unlead(title).split()
    return len(words) >= 2 and all(
        w[:1].isupper() and all(c.isalpha() or c in "'\u2019-" for c in w) for w in words)


def is_per_record(title: str, url_template: str) -> bool:
    """A record page: a `{id}` in the route pattern, a person-name-shaped title, or a person in the
    path (the last segment a slug of 2+ words, each a whole word of the title)."""
    words = re.split(r"[-_]", urlsplit(url_template or "").path.rpartition("/")[2])
    in_path = len(words) >= 2 and all(w.isalnum() and re.search(
        rf"(?<!\w){re.escape(w)}(?!\w)", title or "", re.IGNORECASE) for w in words)
    return "{id}" in (url_template or "") or is_name_shaped(title or "") or in_path


def route_pattern(title: str, url_template: str) -> str:
    """The route sent in place of a withheld title, judged segment by segment: a `{...}` segment
    stays; another becomes `{slug}` when (A) the title is name-shaped and the segment holds two of
    its name words, or (B) it is the last one, holds a letter and a digit or a joiner."""
    parts = urlsplit(url_template or "")
    segs = parts.path.split("/")
    last = max((i for i, s in enumerate(segs) if s), default=-1)
    names = set(_WORD.findall(_unlead(title or "").lower())) if is_name_shaped(title or "") else ()

    def slugged(i: int, seg: str) -> bool:
        if re.fullmatch(r"\{[^{}]*\}", seg):
            return False
        if sum(w in names for w in _WORD.findall(seg.replace("%20", " ").lower())) >= 2:
            return True
        return i == last and bool(re.search(r"[^\W\d_]", seg)
                                  and (re.search(r"\d", seg) or _JOINED.search(seg)))

    out = ["{slug}" if slugged(i, seg) else seg for i, seg in enumerate(segs)]
    return urlunsplit(parts._replace(path="/".join(out)))


def screen_label(title: str, url_template: str, scrub: Callable[[str], str]) -> str:
    """The screen text the call may send: the title, or on a per-record screen the route pattern
    instead; only when it holds no `{{` and the outbound mask leaves it unchanged, else empty."""
    route = url_template or ""
    shown = route_pattern(title, route) if is_per_record(title, route) else title or ""
    return shown if "{{" not in shown and mask_outbound(scrub(shown)) == shown else ""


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
_SEPARATORS = frozenset(".\u00b7/_()-\u2013\u2014\u2212")  # middle dot, en and em dash, minus
_JOINERS = frozenset(",;|*\\xX")  # join digit groups only when both sides hold 2+ digits
_DATE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})"
                   r"(?:[ T](?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?)?")  # date, clock time


def _is_separator(c: str) -> bool:
    return c in _SEPARATORS or c.isspace() or unicodedata.category(c) == "Cf"


def _date_end(text: str, i: int) -> int:
    """End of a real calendar date (1900-2100, optional HH:MM[:SS]) at `i`, else 0."""
    if i and (text[i - 1].isalnum() or text[i - 1] == "_"):
        return 0
    if not (m := _DATE.match(text, i)):
        return 0
    try:
        year = date.fromisoformat(m.group(1)).year
    except ValueError:
        return 0
    tail = text[m.end():m.end() + 1]
    return m.end() if 1900 <= year <= 2100 and not (tail.isalnum() or tail == "_") else 0


def _atom(text: str, i: int) -> tuple[int, int, bool] | None:
    """The digit-bearing piece at `i`: (end, digit count, is a valid date), or None."""
    if end := _date_end(text, i):
        return end, sum(c.isdecimal() for c in text[i:end]), True
    j = i
    while j < len(text) and text[j].isdecimal():
        j += 1
    return (j, j - i, False) if j > i else None


def _joins(text: str, i: int, glen: int) -> bool:
    """Whether the character at `i` links two digit groups of one run."""
    if text[i] in _JOINERS and glen >= 2:
        j = i + 1
        while j < len(text) and text[j].isdecimal():
            j += 1
        return j - i - 1 >= 2
    return _is_separator(text[i])


def _runs(text: str) -> list[tuple[int, int, int, bool]]:
    """(start, end, digits, only dates) of each run of digit groups and valid dates joined by
    separators. A date stands alone only when nothing but dates is in its run (X20(h))."""
    runs: list[tuple[int, int, int, bool]] = []
    cur: list = []  # the open run: [start, end, digits, only dates]
    i = glen = 0
    while i < len(text):
        if atom := _atom(text, i):
            cur = cur or [i, 0, 0, True]
            cur[1:] = [atom[0], cur[2] + atom[1], cur[3] and atom[2]]
            i, glen = atom[0], 2 if atom[2] else atom[1]
            continue
        if cur and not _joins(text, i, glen):
            runs.append((cur[0], cur[1], cur[2], cur[3]))
            cur = []
        i, glen = i + 1, 0
    return runs + ([(cur[0], cur[1], cur[2], cur[3])] if cur else [])


def zero_digits(text: str) -> str:
    """Every run of 8+ digits (any Unicode digits, across the X20(g) separators) becomes as many
    zeros; a valid ISO date (1900-2100) is exempt only when no other digit group is joined to it
    (X20(h)); `dd/mm/yyyy` is not (an open owner decision)."""
    out, pos = [], 0
    for start, end, digits, only_dates in _runs(text):
        if digits >= 8 and not only_dates:
            start -= 1 if start > pos and text[start - 1] == "+" else 0
            out += [text[pos:start], "0" * digits]
            pos = end
    return "".join(out) + text[pos:]


# --- typed: URL forms (X20(i)) -----------------------------------------------------------------
_SCHEME_HOST = re.compile(r"(?:(\b[a-z][a-z0-9+.\-]{0,31}://)|\bwww\.)[^\s/?#]*", re.IGNORECASE)
_PROTO_REL = re.compile(r"(?<![\w:/])//[^\s/?#]+")
_NO_LINK = re.compile(r"(?<!\w)(?:mailto|javascript|vbscript|data|file):\S+", re.IGNORECASE)
_IPV6 = re.compile(r"\[[0-9a-f:.]*:[0-9a-f:.]*\](?::\d+)?", re.IGNORECASE)
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?!\w)")
_DOT = "[.\u3002\uff0e\uff61]"  # full stop, ideographic, full-width, half-width ideographic
_LABEL = r"(?:(?!_)[\w\-])"  # a letter, digit or hyphen of any script
_DOMAIN = re.compile(rf"(?<![\w@.\u3002\uff0e\uff61\-]){_LABEL}+(?:{_DOT}{_LABEL}+)*{_DOT}"
                     rf"(?:xn--[a-z0-9\-]+|[^\W\d_]{{2,24}})(?::\d+)?(?![\w\-@])",
                     re.IGNORECASE)  # linear: no nested optional label group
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
    """Every host becomes `autotester.invalid` (path kept): scheme://, www., protocol-relative,
    userinfo, IP, bare domains, also written encoded; mailto:/javascript:/data: URLs are cut."""
    out = _rewrite(text)
    if "%" in text or "&" in text or "\\" in text:
        decoded = decode_all(text)
        if decoded != text and (alt := _rewrite(decoded)) != decoded:
            return alt
    return out


# --- typed: encoded addresses (X20(a)) and the cap (X20(c)) ------------------------------------
MAX_TYPED = 200  # no typed value is longer, whatever the field's own maxlength
_ADDRESS = re.compile(r"[^\s@]@[^\s@]")


def decode_address(text: str) -> str:
    """`text` decoded as `decode_all` does (the full-width at sign read as `@`) when the decoded
    text holds an address, so an encoded real address is never typed; else `text` as it is."""
    decoded = decode_all(text).replace("\uff20", "@")
    return decoded if decoded != text and _ADDRESS.search(decoded) else text


def cap_for(maxlength: int | None) -> int:
    """The field's `maxlength`, or `MAX_TYPED` when it declares none or a larger one."""
    return MAX_TYPED if maxlength is None else min(maxlength, MAX_TYPED)
