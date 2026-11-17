path = "C:/Users/Mario Rincón Sanz/Documents/PROYECTO/backend/app/mappers/user_mapper.py"
with open(path, "rb") as f:
    raw = f.read()

text = raw.decode("utf-8").replace("\r\n", "\n")

old_func = (
    "def _format_joined(value: Any) -> str | None:\n"
    '    """Return a readable join date such as "June 2017".\n'
    "\n"
    "    Seeded users store `joined` as `{\"month\": \"June\", \"year\": 2017}`; plain\n"
    "    strings are returned trimmed and any other value becomes None.\n"
    '    """\n'
    "    if isinstance(value, dict):\n"
    "        parts = [\n"
    "            part\n"
    "            for part in (_safe_str_or_none(value.get(\"month\")), _safe_str_or_none(value.get(\"year\")))\n"
    "            if part\n"
    "        ]\n"
    '        return " ".join(parts) or None\n'
    "\n"
    "    return _safe_str_or_none(value)\n"
)
assert old_func in text, "old _format_joined not found"

new_func = (
    "def _build_joined(value: Any) -> dict[str, Any] | None:\n"
    '    """Return `{"month": "June", "year": 2017}` or None.\n'
    "\n"
    "    The profile UI formats the join date from a month (English name) and a\n"
    "    year, so the stored structure is passed through instead of being\n"
    "    flattened into a string. Incomplete or malformed values become None.\n"
    '    """\n'
    "    if not isinstance(value, dict):\n"
    "        return None\n"
    "\n"
    "    month = _safe_str_or_none(value.get(\"month\"))\n"
    "    year = value.get(\"year\")\n"
    "\n"
    "    if month is None or isinstance(year, bool):\n"
    "        return None\n"
    "\n"
    "    try:\n"
    "        return {\"month\": month, \"year\": int(year)}\n"
    "    except (TypeError, ValueError):\n"
    "        return None\n"
)
text = text.replace(old_func, new_func, 1)

old_call = '        "joined": _format_joined(user_doc.get("joined")),\n'
new_call = '        "joined": _build_joined(user_doc.get("joined")),\n'
assert old_call in text, "joined call not found"
text = text.replace(old_call, new_call, 1)

text = text.replace("\n", "\r\n")
with open(path, "wb") as f:
    f.write(text.encode("utf-8"))

print("user_mapper.py patched")