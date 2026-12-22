"""generate_saved_lists.py - deterministic "users saved public lists" (no randomness)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import functools

from json_io import dumps, read_json
from jsutil import (
    arg,
    console_error,
    date_parse,
    hash_hex,
    js_floor,
    js_max,
    js_min,
    js_parse_int,
    js_slice,
    js_sorted,
    js_str,
    js_truthy,
    locale_compare,
    setup_io,
    to_iso,
    unit_from_key,
    write_stdout,
)

setup_io()

REFERENCE_END_MS = date_parse('2026-09-19T00:00:00.000Z')
MAX_PER_USER = js_parse_int(arg(0, '8'), 10)
LISTS_PATH = arg(1, 'user_lists.json')
USERS_PATH = arg(2, 'users.json')


def id_from_natural_key(key):
    return hash_hex(f'saved-list:{key}')[:24]


def pick_n_deterministic(candidates, n, key):
    # Hash ranking gives each user a stable saved-list subset across runs.
    scored = [{'item': item, 'score': hash_hex(f"{key}|{item['_id']}")} for item in candidates]
    scored.sort(key=functools.cmp_to_key(
        lambda a, b: locale_compare(a['score'], b['score']) or locale_compare(a['item']['_id'], b['item']['_id'])))
    return [x['item'] for x in js_slice(scored, 0, n)]


lists = read_json(LISTS_PATH)
users = read_json(USERS_PATH)
if not isinstance(lists, list) or not isinstance(users, list):
    console_error(f'Could not load "{LISTS_PATH}" and/or "{USERS_PATH}" (resolved against {os.getcwd()}).')
    sys.exit(1)
public_lists = sorted(
    [list_doc for list_doc in lists if list_doc.get('visibility') == 'public'],
    key=functools.cmp_to_key(
        lambda a, b: locale_compare(js_str(a.get('_id')), js_str(b.get('_id')))
    ),
)
user_ids = js_sorted([u.get('_id') for u in users if js_truthy(u.get('_id'))])
if not public_lists or not user_ids:
    console_error('Need at least one public list and one user to generate saved lists.')
    sys.exit(1)

WINDOW_START_MS = date_parse('2024-01-01T00:00:00.000Z')


def saved_count_for_user(user_id, available):
    if not available:
        return 0
    if unit_from_key(f'saved-empty:{user_id}') < 0.35:
        return 0
    tiers = ['light', 'light', 'regular', 'regular', 'power']
    tier = tiers[js_floor(unit_from_key(f'saved-tier:{user_id}') * len(tiers))]
    ranges = {'light': [1, 2], 'regular': [3, 5], 'power': [6, MAX_PER_USER]}
    lo, hi_ = ranges[tier]
    hi = js_max(lo, js_min(hi_, MAX_PER_USER, available))
    count = lo + js_floor(unit_from_key(f'saved-count:{user_id}') * (hi - lo + 1))
    return js_min(count, available)


def saved_at_for(user_id, lst):
    created_ms = date_parse(lst['createdAt']) if js_truthy(lst.get('createdAt')) else WINDOW_START_MS
    # A list cannot be saved before it exists; clamp missing/old dates to the window start.
    from_ms = js_max(created_ms, WINDOW_START_MS)
    span = js_max(1, REFERENCE_END_MS - from_ms)
    ms = from_ms + js_floor(unit_from_key(f"saved-at:{user_id}|{lst['_id']}") * span)
    return to_iso(ms)


def _by_saved_at(a, b):
    diff = date_parse(b['savedAt']) - date_parse(a['savedAt'])
    if diff != diff or diff == 0:  # NaN or 0 are falsy in JS
        return locale_compare(js_str(a['_id']), js_str(b['_id']))
    return diff


results = []
for user_id in user_ids:
    candidates = [
        list_doc for list_doc in public_lists if list_doc.get('createdByUserId') != user_id
    ]
    count = saved_count_for_user(user_id, len(candidates))
    if not count:
        continue
    chosen = pick_n_deterministic(candidates, count, f'saved-pick:{user_id}')
    user_records = [
        {
            '_id': id_from_natural_key(f"{user_id}|{list_doc['_id']}"),
            'savedAt': saved_at_for(user_id, list_doc),
            'listId': list_doc['_id'],
            'userId': user_id,
        }
        for list_doc in chosen
    ]
    user_records.sort(key=functools.cmp_to_key(_by_saved_at))
    results.extend(user_records)

write_stdout(dumps(results) + '\n')
