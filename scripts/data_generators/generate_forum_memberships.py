"""generate_forum_memberships.py - plausible forum-membership records.

Usage:
  python generate_forum_memberships.py [maxPerForum] [forumsJsonPath] [usersJsonPath] > output.json

Each forum gets 1 admin (the forum's own creator), 1-2 moderators and several
members, with no user appearing twice in the same forum. Status is mostly
"active"; admins/moderators are always active.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import (arg, console_error, js_max, js_parse_int, js_truthy, random_hex_id,
                    setup_io, to_iso, write_stdout)

setup_io()

MAX_PER_FORUM = js_parse_int(arg(0, '8'), 10)
FORUMS_PATH = arg(1, 'forums.json')
USERS_PATH = arg(2, 'users.json')

forums = read_json(FORUMS_PATH) or []
users = read_json(USERS_PATH) or []
USER_IDS = [u.get('_id') for u in users if js_truthy(u.get('_id'))]

if not forums or len(USER_IDS) < 4:
    console_error('Need at least one forum and a handful of users to generate memberships.')
    sys.exit(1)


def random_status(is_leadership):
    if is_leadership:
        return 'active'  # admins/moderators stay active in this dataset
    return F.helpers.array_element(['active', 'active', 'active', 'active', 'active', 'pending', 'banned', 'left'])


def seed_date_for_forum():
    # Most memberships in a forum cluster around one join wave.
    return F.date.between(from_='2025-11-01T00:00:00.000Z', to='2026-06-01T00:00:00.000Z')


results = []

for forum in forums:
    forum_id = forum.get('_id')
    seed_date = seed_date_for_forum()
    cursor_ms = seed_date

    used_users = set()

    def pick_user():
        tries = 0
        while True:
            candidate = F.helpers.array_element(USER_IDS)
            tries += 1
            if not (candidate in used_users and tries < 30):
                break
        used_users.add(candidate)
        return candidate

    # Admin = the forum's own creator, matching the sample's pattern.
    creator = forum.get('createdByUserId')
    admin_id = creator if js_truthy(creator) and creator in USER_IDS else pick_user()
    used_users.add(admin_id)
    cursor_ms += F.number.int(min=2, max=10)
    results.append({
        '_id': random_hex_id(24),
        'role': 'admin',
        'memberSince': to_iso(cursor_ms),
        'status': 'active',
        'forumId': forum_id,
        'userId': admin_id,
    })

    # 1-2 moderators.
    mod_count = F.number.int(min=1, max=2)
    for _ in range(mod_count):
        if len(used_users) >= len(USER_IDS):
            break
        cursor_ms += F.number.int(min=2, max=10)
        results.append({
            '_id': random_hex_id(24),
            'role': 'moderator',
            'memberSince': to_iso(cursor_ms),
            'status': 'active',
            'forumId': forum_id,
            'userId': pick_user(),
        })

    # Remaining regular members, up to MAX_PER_FORUM total for this forum.
    member_slots = js_max(0, MAX_PER_FORUM - 1 - mod_count)
    member_count = F.number.int(min=1, max=member_slots if js_truthy(member_slots) else 1)
    for _ in range(member_count):
        if len(used_users) >= len(USER_IDS):
            break
        # Most members join near the seed wave; occasionally someone joins much
        # later, spread out over months, to vary memberSince ranges.
        if F.datatype.boolean(0.85):
            join_date = cursor_ms + F.number.int(min=5, max=600)
        else:
            join_date = F.date.between(from_=seed_date, to='2026-09-19T00:00:00.000Z')
        results.append({
            '_id': random_hex_id(24),
            'role': 'member',
            'memberSince': to_iso(join_date),
            'status': random_status(False),
            'forumId': forum_id,
            'userId': pick_user(),
        })

write_stdout(dumps(results))
