"""generate_follows.py - deterministic follows between users (no randomness)."""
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
    js_sorted,
    js_truthy,
    locale_compare,
    setup_io,
    to_iso,
    unit_from_key,
    write_stdout,
)

setup_io()

REFERENCE_END_MS = date_parse('2026-09-19T00:00:00.000Z')
START_MS = date_parse('2024-01-01T00:00:00.000Z')
USERS_PATH = arg(0, 'users.json')


def id_from_natural_key(key):
    return hash_hex(f'follow:{key}')[:24]


def pick_n_deterministic(candidates, n, key):
    # Hash ranking makes the chosen subset repeatable and independent of input order.
    scored = [{'id': i, 'score': hash_hex(f'{key}|{i}')} for i in candidates]
    scored.sort(key=functools.cmp_to_key(
        lambda a, b: locale_compare(a['score'], b['score']) or locale_compare(a['id'], b['id'])))
    return [x['id'] for x in scored[:n]]


users = read_json(USERS_PATH)
if not isinstance(users, list) or len(users) < 2:
    console_error('Need at least two users to generate follows.')
    sys.exit(1)
user_ids = js_sorted([u.get('_id') for u in users if js_truthy(u.get('_id'))])

results = []
for follower_id in user_ids:
    candidates = [i for i in user_ids if i != follower_id]  # no self-follow
    max_n = js_min(5, len(candidates))
    count = 1 + js_floor(unit_from_key(f'follow-count:{follower_id}') * max_n)  # >=1
    chosen = pick_n_deterministic(candidates, count, f'follow-pick:{follower_id}')
    for followed_id in chosen:
        natural_key = f'{follower_id}|{followed_id}'
        ms = START_MS + js_floor(unit_from_key(f'follow-at:{natural_key}') * js_max(1, REFERENCE_END_MS - START_MS))
        results.append({
            '_id': id_from_natural_key(natural_key),
            'followerId': follower_id,
            'followedId': followed_id,
            'createdAt': to_iso(ms),
        })
# deterministic order
results.sort(key=functools.cmp_to_key(
    lambda a, b: locale_compare(a['followerId'], b['followerId']) or locale_compare(a['followedId'], b['followedId'])))
write_stdout(dumps(results) + '\n')
