"""generate_opinions.py - opinion posts for Sunreach (generate_posts only makes news).

Two kinds, matching the backend rules in PostService.create_post:
- follower opinions: visibility.scope "followers", container = the author's own user;
- forum opinions: visibility.scope "forum", authored by an ACTIVE member of that forum.

Usage:
  python generate_opinions.py [count] [usersJson] [forumsJson] [membershipsJson] > opinions.json
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


from jsfaker import F
from json_io import dumps, parse_json
from jsutil import (
    arg,
    js_parse_int,
    js_to_length,
    random_hex_id,
    random_public_id,
    setup_io,
    to_iso,
    write_stderr,
    write_stdout,
)

setup_io()

N = js_parse_int(arg(0, "14"), 10)
USERS_PATH = arg(1, "users.json")
FORUMS_PATH = arg(2, "forums.json")
MEMBERSHIPS_PATH = arg(3, "forum_memberships.json")

# Seed exports use several labels for memberships that are currently active.
ACTIVE_MEMBERSHIP_STATUSES = {"active", "accepted", "member", "joined"}


def load(file):
    with open(os.path.abspath(os.path.join(os.getcwd(), file)), "rb") as fh:
        raw = fh.read().decode("utf-8", errors="replace")
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    return parse_json(raw)


users = [u for u in load(USERS_PATH) if u.get("isActive") is not False]
active_user_ids = {u.get("_id") for u in users}
forums = load(FORUMS_PATH)
members_by_forum = {}
for m in load(MEMBERSHIPS_PATH):
    if m.get("status") not in ACTIVE_MEMBERSHIP_STATUSES or m.get("userId") not in active_user_ids:
        continue
    members_by_forum.setdefault(m.get("forumId"), []).append(m["userId"])
forums_with_members = [f for f in forums if len(members_by_forum.get(f.get("_id")) or []) > 0]

OPINION_TEXTS = [
    "The new bus lane is overdue, but the rollout plan ignores the neighborhoods that depend on line 6 the most.",
    (
        "Unpopular take: free flu shots are the best public-health spend this year "
        "and every city should copy the weekend clinics."
    ),
    (
        "Housing policy keeps focusing on supply while enforcement of existing "
        "tenant rights stays underfunded."
    ),
    (
        "Local reporting works best when the community can challenge it. "
        "Corrections should be as visible as the original story."
    ),
    "The storm response was good, the communication was not. Alerts reached half the affected streets too late.",
    "I would rather read three verified paragraphs than a viral thread with no sources attached.",
    "Congestion charges only work if transit improves first. Doing it in the other order punishes commuters.",
    (
        "The festival lineup is great, but the free archive of past sessions is "
        "the real contribution to the neighborhood."
    ),
    (
        "Open data dashboards are only useful when someone maintains them. "
        "Abandoned dashboards erode trust faster than no dashboard."
    ),
    "Moderation transparency reports should list what was removed and why, not only how many items were removed.",
    "A four-day week sounds radical until you look at what meetings actually cost every team.",
    "Public libraries remain the most underrated civic infrastructure we have.",
]


def stats_for_tier(tier):
    base = {
        "small": [2, 0, 1, 0, 40],
        "medium": [24, 2, 9, 3, 420],
        "large": [140, 9, 48, 21, 3100],
        "viral": [900, 60, 310, 120, 21000],
    }[tier]
    return {"likes": base[0], "dislikes": base[1], "comments": base[2], "reposts": base[3], "views": base[4]}


def make_opinion(index):
    in_forum = index % 2 == 1 and len(forums_with_members) > 0
    date = to_iso(F.date.between(from_="2024-09-01T00:00:00.000Z", to="2024-11-01T00:00:00.000Z"))

    if in_forum:
        forum = F.helpers.array_element(forums_with_members)
        author_id = F.helpers.array_element(members_by_forum[forum["_id"]])
        container = {"type": "forum", "id": forum["_id"]}
        scope = "forum"
    else:
        author_id = F.helpers.array_element(users).get("_id")
        container = {"type": "user", "id": author_id}
        scope = "followers"

    return {
        "_id": random_hex_id(24),
        "publicId": random_public_id(),
        "type": "opinion",
        "authorId": author_id,
        "container": container,
        "text": F.helpers.array_element(OPINION_TEXTS),
        "attachments": {"links": [], "media": []},
        "stats": stats_for_tier(F.helpers.array_element(["small", "medium", "large"])),
        "visibility": {"scope": scope},
        "status": "published",
        "publishedAt": date,
        "updatedAt": date,
        "newsData": None,
        "opinionData": {"tone": "Opinion"},
    }


opinions = [make_opinion(i) for i in range(js_to_length(N))]
write_stdout(dumps(opinions) + "\n")
n_forum = sum(1 for o in opinions if o["container"]["type"] == "forum")
n_user = sum(1 for o in opinions if o["container"]["type"] == "user")
write_stderr(f"{len(opinions)} opinions generated ({n_forum} forum, {n_user} followers).\n")
