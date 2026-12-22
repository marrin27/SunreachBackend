"""generate_user_lists.py - deterministic curated lists per user (no randomness)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from json_io import dumps, read_json
from jsutil import (
    arg,
    date_parse,
    hash_hex,
    js_floor,
    js_max,
    js_min,
    js_parse_int,
    js_slice,
    js_sorted,
    js_truthy,
    setup_io,
    to_iso,
    unit_from_key,
    write_stdout,
)

setup_io()

REFERENCE_END_MS = date_parse("2026-09-19T00:00:00.000Z")
CREATED_FROM_MS = date_parse("2023-08-01T00:00:00.000Z")
CREATED_TO_MS = date_parse("2026-06-01T00:00:00.000Z")

N = js_parse_int(arg(0, "12"), 10)
USERS_PATH = arg(1, "users.json")


def id_from_natural_key(key):
    return hash_hex(f"user-list:{key}")[:24]


def pick_by_unit(items, unit):
    idx = js_min(len(items) - 1, js_floor(unit * len(items)))
    return items[idx]


def date_between(key, from_ms, to_ms):
    ms = from_ms + js_floor(unit_from_key(key) * js_max(1, to_ms - from_ms))
    return to_iso(ms)


users = read_json(USERS_PATH) or []
user_ids = js_sorted([u.get("_id") for u in users if js_truthy(u.get("_id"))])

LIST_TEMPLATES = [
    ["Read Later", "Private folder for long-form pieces I want to get back to when I have time.", "private"],
    [
        "Daily Commute",
        "Transit, bike-share and traffic alerts collected so they\u2019re handy every morning.",
        "public",
    ],
    ["Weekend Culture", "Events, exhibitions and interviews to go through calmly before Saturday.", "public"],
    [
        "Local Emergencies",
        "Civil protection alerts and cross-checked reports from fire, police and verified neighbors.",
        "public",
    ],
    [
        "Investigations Tracker",
        "Dossier of ongoing reporting I need to review and cross-reference with other sources.",
        "public",
    ],
    ["Energy & Climate", "News and analysis on the energy transition, pricing and climate policy.", "public"],
    ["Active Forums", "Tracking list for the forums I\u2019m actively participating in.", "private"],
    ["Sports Highlights", "Competitions, analysis and standout sports stories.", "public"],
    ["Civic Tech", "Local innovation, open government and citizen labs.", "public"],
    ["Public Health", "Health alerts, studies and community wellbeing recommendations.", "public"],
    ["Housing Watch", "Rent regulation, public housing programs and new development reports.", "public"],
    ["Deep Dives", "Longer explainers and data-driven stories worth a second read.", "private"],
    ["Weather Watch", "Storm tracking, forecasts and safety advisories for the region.", "public"],
    ["Newsroom Notes", "Internal-style bookmarks for sourcing, verification threads and follow-ups.", "private"],
    ["Neighborhood Digest", "A rotating shortlist of block-level updates worth sharing with neighbors.", "public"],
]

DEFAULT_SORT_POOL = ["manual", "manual", "manual", "manual", "recent", "oldest", "addedRecent"]
VALID_SORTS = {"manual", "recent", "oldest", "addedRecent", "addedFirst", "popular"}

selected_templates = js_slice(LIST_TEMPLATES, 0, js_min(N, len(LIST_TEMPLATES)))
results = []
for index, template in enumerate(selected_templates):
    name, description, default_visibility = template
    # With no users, JS indexes userIds[NaN] -> undefined: the key is omitted from the JSON.
    created_by_user_id = user_ids[index % len(user_ids)] if user_ids else None
    # The natural key also seeds each list's generated attributes, so reruns are stable.
    natural_key = f"{'undefined' if created_by_user_id is None else created_by_user_id}|{name}"
    _id = id_from_natural_key(natural_key)
    created_at = date_between(f"created:{natural_key}", CREATED_FROM_MS, CREATED_TO_MS)
    never_edited = unit_from_key(f"edited:{natural_key}") < 0.5
    updated_at = (
        created_at if never_edited else date_between(f"updated:{natural_key}", date_parse(created_at), REFERENCE_END_MS)
    )
    visibility = (
        default_visibility
        if unit_from_key(f"visibility:{natural_key}") < 0.8
        else ("private" if default_visibility == "public" else "public")
    )
    default_sort = pick_by_unit(DEFAULT_SORT_POOL, unit_from_key(f"sort:{natural_key}"))
    if default_sort not in VALID_SORTS:
        default_sort = "manual"
    record = {
        "_id": _id,
        "name": name,
        "description": description,
        "visibility": visibility,
        "defaultSort": default_sort,
        "createdAt": created_at,
        "updatedAt": updated_at,
    }
    if created_by_user_id is not None:
        record["createdByUserId"] = created_by_user_id
    results.append(record)

write_stdout(dumps(results) + "\n")
