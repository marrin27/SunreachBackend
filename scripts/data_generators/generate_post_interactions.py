"""generate_post_interactions.py - plausible interaction records (votes/reposts).

One interaction per (userId, postId, kind); mostly upvotes; ~10% of votes are
flipped later (updatedAt after createdAt); only PUBLISHED posts get any.

Usage:
  python generate_post_interactions.py [count] [postsJsonPath] [usersJsonPath] > output.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


from jsfaker import F
from json_io import dumps, read_json
from jsutil import (
    arg,
    console_error,
    date_parse,
    js_parse_int,
    js_truthy,
    random_hex_id,
    setup_io,
    to_iso,
    write_stdout,
)

setup_io()

TARGET_COUNT = js_parse_int(arg(0, '60'), 10)
POSTS_PATH = arg(1, 'posts.json')
USERS_PATH = arg(2, 'users.json')

posts = read_json(POSTS_PATH)
users = read_json(USERS_PATH)

# Fail loudly instead of inventing ids that would not exist in the other collections.
if not isinstance(posts, list) or not isinstance(users, list):
    console_error(f'Could not load "{POSTS_PATH}" and/or "{USERS_PATH}" (resolved against {os.getcwd()}).')
    sys.exit(1)

POST_IDS = [p.get('_id') for p in posts if not js_truthy(p.get('status')) or p.get('status') == 'published']
USER_IDS = [u.get('_id') for u in users if js_truthy(u.get('_id'))]

if not POST_IDS or not USER_IDS:
    console_error('Need at least one published post and one user to generate interactions.')
    sys.exit(1)


def random_timestamp():
    return F.date.between(from_='2026-04-01T00:00:00.000Z', to='2026-09-19T00:00:00.000Z')


seen = set()  # "userId|postId|kind" - enforce one interaction per user/post/kind
results = []

attempts = 0
MAX_ATTEMPTS = TARGET_COUNT * 20

while len(results) < TARGET_COUNT and attempts < MAX_ATTEMPTS:
    attempts += 1

    user_id = F.helpers.array_element(USER_IDS)
    post_id = F.helpers.array_element(POST_IDS)
    kind = 'vote' if F.datatype.boolean(0.78) else 'repost'
    key = f'{user_id}|{post_id}|{kind}'

    if key in seen:
        continue  # this user already interacted this way on this post
    seen.add(key)

    value = 1 if kind == 'repost' else (1 if F.datatype.boolean(0.75) else -1)
    created_at = random_timestamp()

    # ~10% of votes get changed later; reposts are effectively immutable.
    was_edited = kind == 'vote' and F.datatype.boolean(0.1)
    updated_at = created_at + F.number.int(min=1, max=4000) * 60000 if was_edited else created_at

    results.append({
        '_id': random_hex_id(24),
        'userId': user_id,
        'kind': kind,
        'value': value,
        'createdAt': to_iso(created_at),
        'updatedAt': to_iso(updated_at),
        'postId': post_id,
    })

# Sort chronologically, matching how the sample data reads top to bottom.
results.sort(key=lambda r: date_parse(r['createdAt']))

write_stdout(dumps(results))
