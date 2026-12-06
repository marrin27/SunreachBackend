"""generate_list_posts.py - deterministic posts inside each list (no randomness)."""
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
MAX_PER_LIST = js_parse_int(arg(0, '6'), 10)
LISTS_PATH = arg(1, 'user_lists.json')
POSTS_PATH = arg(2, 'posts.json')


def id_from_natural_key(key):
    return hash_hex(f'list-post:{key}')[:24]


def pick_n_deterministic(sorted_ids, n, key):
    # Stable hash ranking keeps each list's selection unchanged across runs.
    scored = [{'id': i, 'score': hash_hex(f'{key}|{i}')} for i in sorted_ids]
    scored.sort(key=functools.cmp_to_key(
        lambda a, b: locale_compare(a['score'], b['score']) or locale_compare(a['id'], b['id'])))
    return js_sorted([x['id'] for x in js_slice(scored, 0, n)])


def _undefined(v):
    return 'undefined' if v is None else js_str(v)


lists = read_json(LISTS_PATH) or []
posts = read_json(POSTS_PATH) or []
post_ids = js_sorted([
    f.get('_id') for f in posts
    if (not js_truthy(f.get('status')) or f.get('status') == 'published') and js_truthy(f.get('_id'))])
if not lists or not post_ids:
    console_error('Need at least one list and one published post to generate list items.')
    sys.exit(1)

results = []
for lst in lists:
    natural_list_key = js_str(lst['_id'] if lst.get('_id') is not None
                              else f"{_undefined(lst.get('createdByUserId'))}|{_undefined(lst.get('name'))}")
    max_for_list = js_min(MAX_PER_LIST, len(post_ids))
    item_count = 1 + js_floor(unit_from_key(f'count:{natural_list_key}') * max_for_list)
    chosen_posts = pick_n_deterministic(post_ids, js_min(item_count, max_for_list), f'posts:{natural_list_key}')
    from_ms = date_parse(lst['createdAt'] if js_truthy(lst.get('createdAt')) else '2024-01-01T00:00:00.000Z')
    span = js_max(1, REFERENCE_END_MS - from_ms)
    dates = sorted(
        (from_ms + js_floor(unit_from_key(f'added:{natural_list_key}|{post_id}|{i}') * span)
         for i, post_id in enumerate(chosen_posts)),
        reverse=True)
    # Position zero is the newest item, matching the list's display ordering.
    for position, post_id in enumerate(chosen_posts):
        record = {
            '_id': id_from_natural_key(f'{natural_list_key}|{post_id}|{position}'),
            'position': position,
            'addedAt': to_iso(dates[position]),
            'postId': post_id,
        }
        if lst.get('_id') is not None:
            record['listId'] = lst['_id']
        if lst.get('createdByUserId') is not None:
            record['addedByUserId'] = lst['createdByUserId']
        results.append(record)

write_stdout(dumps(results) + '\n')
