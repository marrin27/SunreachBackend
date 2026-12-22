"""generate_reports.py - plausible content-report records.

Usage:
  python generate_reports.py [count] [postsJsonPath] [usersJsonPath] > reports.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import (
    arg,
    console_error,
    js_parse_int,
    js_to_length,
    js_truthy,
    random_hex_id,
    setup_io,
    to_iso,
    write_stdout,
)

setup_io()

N = js_parse_int(arg(0, '15'), 10)
POSTS_PATH = arg(1, 'posts.json')
USERS_PATH = arg(2, 'users.json')

posts = read_json(POSTS_PATH) or []
users = read_json(USERS_PATH) or []
POST_IDS = [f.get('_id') for f in posts if not js_truthy(f.get('status')) or f.get('status') == 'published']
USER_IDS = [u.get('_id') for u in users if js_truthy(u.get('_id'))]

if not POST_IDS or not USER_IDS:
    console_error('Need at least one published post and one user to generate reports.')
    sys.exit(1)

REASON_DETAILS = {
    'misinformation': [
        'The post attributes traffic data to a source that isn\u2019t linked anywhere.',
        'Claims a policy took effect already, but the official date is still weeks away.',
        'Figures don\u2019t match the linked report \u2014 looks like a decimal error.',
    ],
    'spam': [
        'Same post repeated with an unrelated promotional link.',
        'Account has posted this exact text on multiple unrelated threads.',
        'Looks like an automated posting pattern, not a real update.',
    ],
    'harassment': [
        'The text makes personal accusations with no verifiable evidence.',
        'Comment singles out an individual by name in a demeaning way.',
        'Reads as targeted harassment rather than criticism of the story.',
    ],
    'hate_speech': [
        'Generalizes about a group in a way that crosses into hate speech.',
        'Uses a slur in the caption that wasn\u2019t flagged by moderation.',
    ],
    'violence': [
        'Post appears to encourage confrontation at tomorrow\u2019s gathering.',
        'Includes graphic imagery without a content warning.',
    ],
    'other': [
        'Not sure this fits another category, but something feels off about the sourcing.',
        'Possible duplicate account impersonating a verified outlet.',
    ],
}

STATUS_POOL = ['pending', 'pending', 'reviewing', 'dismissed', 'actioned']


def random_timestamp():
    return F.date.between(from_='2026-03-01T00:00:00.000Z', to='2026-09-19T00:00:00.000Z')


results = []
for _ in range(js_to_length(N)):
    reason = F.helpers.array_element(list(REASON_DETAILS.keys()))
    details = F.helpers.array_element(REASON_DETAILS[reason])
    status = F.helpers.array_element(STATUS_POOL)
    created_at = random_timestamp()
    # Anything past "pending" has been touched by a moderator later on.
    updated_at = created_at if status == 'pending' else created_at + F.number.int(min=5, max=3000) * 60000

    results.append({
        '_id': random_hex_id(24),
        'userId': F.helpers.array_element(USER_IDS),
        'reason': reason,
        'details': details,
        'status': status,
        'createdAt': to_iso(created_at),
        'updatedAt': to_iso(updated_at),
        'postId': F.helpers.array_element(POST_IDS),
    })

write_stdout(dumps(results))
