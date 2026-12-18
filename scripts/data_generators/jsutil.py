"""jsutil.py - helpers shared by the data generators.

They reproduce a few JavaScript semantics (truthiness, Math.round, parseInt,
NaN handling) on purpose: the deterministic generators (follows, lists, ...)
must produce byte-identical output to the Node generators that this folder
replaces, so the same seed data can be produced from either toolchain.

Set the SEED environment variable to make the random generators reproducible.

Dates are represented as integer epoch milliseconds (what Date#getTime()
returns); `to_iso()` is Date#toISOString().
"""

import functools
import hashlib
import math
import os
import random
import re
import sys
import unicodedata
from datetime import UTC, datetime, timedelta

# Reproducible runs: SEED=42 python generate_posts.py ...
_SEED = os.environ.get("SEED")
if _SEED:
    # Salted with the script name: with a shared stream, two generators (posts
    # and opinions) could emit the same _id.
    random.seed(f"{_SEED}:{os.path.basename(sys.argv[0])}")

NAN = float("nan")
INF = float("inf")
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
JS_WS = (
    " \t\n\r\v\f\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007"
    "\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)


# ---- process / io -----------------------------------------------------------
def setup_io():
    """Node writes '\\n' verbatim and UTF-8; make Python do the same on Windows."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", newline="\n")
        except Exception:
            pass


def arg(index, default):
    """process.argv[index + 2] || default  (index 0 == first user argument)."""
    args = sys.argv[1:]
    if index < len(args) and js_truthy(args[index]):
        return args[index]
    return default


def write_stdout(text):
    sys.stdout.write(text)
    sys.stdout.flush()


def write_stderr(text):
    sys.stderr.write(text)
    sys.stderr.flush()


def console_error(text):
    write_stderr(text + "\n")


def console_log(text=""):
    write_stdout(str(text) + "\n")


# ---- numbers / truthiness ---------------------------------------------------
def is_nan(x):
    return isinstance(x, float) and x != x


def js_truthy(v):
    if v is None or v is False:
        return False
    if v is True:
        return True
    if isinstance(v, (int, float)):
        return not (v == 0 or is_nan(v))
    if isinstance(v, str):
        return v != ""
    return True  # lists and dicts are truthy in JS, even when empty


def js_parse_int(value, radix=10):
    """parseInt(value, radix): leading-integer parse, NaN when there is none."""
    s = str(value).strip(JS_WS)
    sign = 1
    if s[:1] in ("+", "-"):
        sign = -1 if s[0] == "-" else 1
        s = s[1:]
    if radix == 16 and s[:2].lower() == "0x":
        s = s[2:]
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"[:radix]
    end = 0
    while end < len(s) and s[end].lower() in alphabet:
        end += 1
    if end == 0:
        return NAN
    return sign * int(s[:end], radix)


def js_floor(x):
    if is_nan(x) or x in (INF, -INF):
        return x
    return math.floor(x)


def js_round(x):
    """Math.round: halves round towards +Infinity (Python's round() is banker's)."""
    if is_nan(x) or x in (INF, -INF):
        return x
    r = math.floor(x)
    return r + 1 if x - r >= 0.5 else r


def js_min(*values):
    return NAN if any(is_nan(v) for v in values) else min(values)


def js_max(*values):
    return NAN if any(is_nan(v) for v in values) else max(values)


def js_to_length(n):
    """Array.from({ length: n }): NaN / negatives give an empty array."""
    if is_nan(n) or n <= 0:
        return 0
    return int(n)


def js_slice(seq, start, end):
    """Array#slice(start, end) for non-negative start and a possibly-NaN end."""
    end = 0 if is_nan(end) else end
    return list(seq)[start : int(end) if end not in (INF, -INF) else None]


def js_str(v):
    """String(v)."""
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, float):
        if is_nan(v):
            return "NaN"
        if v in (INF, -INF):
            return "Infinity" if v > 0 else "-Infinity"
        if v.is_integer() and abs(v) < 1e21:
            return str(int(v))
        return repr(v)
    return str(v)


# ---- strings / sorting ------------------------------------------------------
def js_sorted(seq):
    """Array#sort() with no comparator: UTF-16 code-unit order of String(x)."""
    return sorted(seq, key=lambda x: js_str(x).encode("utf-16-be", "surrogatepass"))


_PUNCT_ORDER = "_-,;:!?.'\"()[]{}@*/\\&#%`^+<=>|~$"
_FAST = re.compile(r"^[0-9a-z]*$")


def _collation_key(s):
    primary, secondary, tertiary = [], [], []
    for ch in unicodedata.normalize("NFD", s):
        if unicodedata.combining(ch):
            if secondary:
                secondary[-1] = ord(ch)
            continue
        lower = ch.lower()
        if ch.isspace():
            primary.append((0, ord(ch)))
        elif ch in _PUNCT_ORDER:
            primary.append((1, _PUNCT_ORDER.index(ch)))
        elif ch.isdigit():
            primary.append((3, int(ch)))
        elif ch.isalpha():
            primary.append((4, ord(lower[0])))
        else:
            primary.append((2, ord(ch)))
        secondary.append(0)
        tertiary.append(0 if ch == lower else 1)  # lowercase sorts first (ICU default)
    return primary, secondary, tertiary


def locale_compare(a, b):
    """a.localeCompare(b). Exact for the ids used here ([0-9a-f] hashes and hex
    ObjectIds); for arbitrary strings it approximates ICU root collation
    (punctuation < digits < letters, case-insensitive first, lowercase first)."""
    a, b = js_str(a), js_str(b)
    if _FAST.match(a) and _FAST.match(b):
        return (a > b) - (a < b)
    ka, kb = _collation_key(a), _collation_key(b)
    return (ka > kb) - (ka < kb)


locale_key = functools.cmp_to_key(locale_compare)


# ---- hashing ----------------------------------------------------------------
def hash_hex(value):
    return hashlib.sha256(js_str(value).encode("utf-8")).hexdigest()


def unit_from_key(key):
    return int(hash_hex(key)[:8], 16) / 0xFFFFFFFF


# ---- dates ------------------------------------------------------------------
def to_iso(ms):
    """new Date(ms).toISOString() (throws RangeError on NaN, like JS)."""
    if is_nan(ms) or ms in (INF, -INF):
        raise ValueError("Invalid time value")
    ms = int(ms)
    dt = _EPOCH + timedelta(milliseconds=ms)
    return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}.{ms % 1000:03d}Z"


_ISO_RE = re.compile(
    r"^([+-]\d{6}|\d{4})(?:-(\d{2})(?:-(\d{2}))?)?"
    r"(?:T(\d{2}):(\d{2})(?::(\d{2})(?:[.,](\d+))?)?(Z|[+-]\d{2}:\d{2})?)?$"
)


def date_parse(value):
    """Date.parse() for ISO-8601 strings (the only format the scripts use)."""
    if not isinstance(value, str):
        return NAN
    m = _ISO_RE.match(value.strip(JS_WS))
    if not m:
        return NAN
    year, month, day, hh, mm, ss, frac, tz = m.groups()
    try:
        naive = datetime(int(year), int(month or 1), int(day or 1))
        h, mi, s = int(hh or 0), int(mm or 0), int(ss or 0)
        if h > 24 or mi > 59 or s > 59 or (h == 24 and (mi or s)):
            return NAN
    except ValueError:
        return NAN
    millis = int((frac or "0")[:3].ljust(3, "0"))
    base = (naive - datetime(1970, 1, 1)) // timedelta(milliseconds=1)
    base += ((h * 60 + mi) * 60 + s) * 1000 + millis
    if tz is None:
        if hh is None:  # date-only forms are UTC
            return base
        # date-time without offset: local time
        local = datetime(naive.year, naive.month, naive.day, min(h, 23), mi, s).astimezone()
        return base - int(local.utcoffset().total_seconds() * 1000)
    if tz == "Z":
        return base
    sign = 1 if tz[0] == "+" else -1
    return base - sign * (int(tz[1:3]) * 60 + int(tz[4:6])) * 60000


# ---- random ids -------------------------------------------------------------
def random_hex_id(length):
    return "".join(random.choice("0123456789abcdef") for _ in range(length))


_PUBLIC_ID_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def random_public_id(length=8):
    return "".join(random.choice(_PUBLIC_ID_CHARS) for _ in range(length))
