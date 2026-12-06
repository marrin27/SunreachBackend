"""generate-follows.legacy.js - the OLD random follows generator, kept for reference.

NOTE: this is a LITERAL port, bugs included. The original has three:
  1. parseInt(process.argv[2] || '6', 6) uses radix 6, so the default '6' parses
     to NaN (digit 6 is invalid in base 6) and the generator prints [].
  2. `from` is never defined (ReferenceError as soon as the loop runs).
  3. `randomHexId` is never defined either.
Python raises NameError for 2 and 3 in the same places JS raises ReferenceError.
Use generate_follows.py instead.

Usage:
  python generate_follows_legacy.py [maxFollowers] [usersJsonPath] > follows.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json

from jsfaker import F
from json_io import dumps, parse_json
from jsutil import arg, console_error, js_parse_int, js_truthy, setup_io, to_iso, write_stdout

setup_io()

MAX_FOLLOWERS = js_parse_int(arg(0, '6'), 6)
USERS_PATH = arg(1, 'users.json')


def load_json(file_path):
    try:
        with open(os.path.abspath(os.path.join(os.getcwd(), file_path)), 'r', encoding='utf-8') as fh:
            return json.loads(fh.read())
    except Exception:
        return None


users = load_json(USERS_PATH) or []

if not users:
    console_error('Need at least one user to generate follows.')
    sys.exit(1)

results = []

for user in users:
    item_count = F.number.int(min=1, max=MAX_FOLLOWERS) + 1
    used_users = set()
    chosen_users = []
    tries = 0
    while len(chosen_users) < item_count and tries < item_count * 10:
        tries += 1
        user_id = F.helpers.array_element([u.get('_id') for u in users])
        if user_id in used_users:
            continue
        used_users.add(user_id)
        chosen_users.append(user_id)

    followed_id = chosen_users.pop() if chosen_users else None

    # Most-recently-added item is position 0 ... (see the original comment).
    # `from_` is intentionally undefined: the original references an undefined `from`.
    dates = sorted(
        (F.date.between(from_=from_, to='2026-09-19T00:00:00.000Z') for _ in chosen_users),  # noqa: F821
        reverse=True)

    for position, user_id in enumerate(chosen_users):
        results.append({
            '_id': random_hex_id(24),  # noqa: F821 - undefined in the original too
            'followerId': user_id,
            'followedId': followed_id,
            'createdAt': to_iso(dates[position]),
        })

write_stdout(dumps(results))
