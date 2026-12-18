"""generate_notifications.py - notification records for Sunreach.

Notifications are built ONLY from real relationships between documents that
already exist. Nothing is invented: every post, comment and user referenced by
a notification is a real document, and they are consistent with each other.

Rules per type (a candidate that breaks one is never generated):
- "replies": a reply whose root comment belongs to the SAME post. Recipient =
  the mentioned thread author when a valid leading mention identifies one,
  otherwise the root author. Actor = author of the reply (never the same user).
  occurredAt = reply creation time.
- "subscriptions": a published post by a user the recipient follows (visible
  to them: global scope, or followers scope because they follow the author),
  or a published post inside a list the recipient owns or saved
  ("New post in your list"). actor = the post's author.
- "mentions": a post whose text really contains "@handle" of the recipient
  (who can see it). actor = the post's author. When no post text mentions
  anybody, no mention notification is generated.
- "forums": a published post inside a forum; recipient = another ACTIVE member
  of that forum, actor = the post's author (also an active member).

Only active users take part, and only published posts are referenced.

Usage:
  python generate_notifications.py [count] [posts] [users] [comments]
    [memberships] [follows] [userLists] [listPosts] [savedLists] > notifications.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import arg, js_parse_int, random_hex_id, setup_io, write_stderr, write_stdout

setup_io()

N = js_parse_int(arg(0, "30"), 10)
POSTS_PATH = arg(1, "posts.json")
USERS_PATH = arg(2, "users.json")
COMMENTS_PATH = arg(3, "post_comments.json")
MEMBERSHIPS_PATH = arg(4, "forum_memberships.json")
FOLLOWS_PATH = arg(5, "follows.json")
USER_LISTS_PATH = arg(6, "user_lists.json")
LIST_POSTS_PATH = arg(7, "list_posts.json")
SAVED_LISTS_PATH = arg(8, "saved_lists.json")

posts = read_json(POSTS_PATH) or []
users = read_json(USERS_PATH) or []
comments = read_json(COMMENTS_PATH) or []
memberships = read_json(MEMBERSHIPS_PATH) or []
follows = read_json(FOLLOWS_PATH) or []
user_lists = read_json(USER_LISTS_PATH) or []
list_posts = read_json(LIST_POSTS_PATH) or []
saved_lists = read_json(SAVED_LISTS_PATH) or []


def is_published(post):
    # Older seed posts may omit status; they count as published.
    return not post.get("status") or post.get("status") == "published"


ACTIVE_USERS = {user["_id"]: user for user in users if user.get("isActive") is not False and user.get("_id")}


def is_active_user(user_id):
    return user_id in ACTIVE_USERS


posts_by_id = {post["_id"]: post for post in posts}
comments_by_id = {comment["_id"]: comment for comment in comments}

# forumId -> active member ids; followerId -> followed ids
members_by_forum = {}
for membership in memberships:
    if membership.get("status") == "active":
        members_by_forum.setdefault(membership.get("forumId"), set()).add(membership.get("userId"))

following_of = {}
for follow in follows:
    following_of.setdefault(follow.get("followerId"), set()).add(follow.get("followedId"))


def can_see(user_id, post):
    """True when the user can actually open the post from their timeline or lists."""
    if not is_published(post) or not is_active_user(post.get("authorId")):
        return False
    container = post.get("container") or {}
    scope = (post.get("visibility") or {}).get("scope")
    if container.get("type") == "forum":
        return user_id in members_by_forum.get(container.get("id"), ())
    if scope == "global":
        return True
    if scope == "followers":
        return post.get("authorId") in following_of.get(user_id, ())
    return False


EVENT_TEXT = {
    "follow": "New post",
    "list": "New post in your list",
    "reply": "Replied to your comment",
    "mention": "Mentioned you in a post",
    "forums": ["New update in your forum", "New notice in your forum", "New thread in your forum"],
}


def base(type_, source, event_text, recipient_id, actor_id, occurred_at):
    return {
        "_id": random_hex_id(24),
        "source": source,
        "type": type_,
        "eventText": event_text,
        "recipientId": recipient_id,
        "actorId": actor_id,
        "occurredAt": occurred_at,
    }


# Candidate pools hold zero-argument builders, so every pick is built lazily.
pools = {"subscriptions": [], "replies": [], "mentions": [], "forums": []}


def add(pool, type_, source, event_text, recipient_id, actor_id, occurred_at):
    pools[pool].append(lambda: base(type_, source, event_text, recipient_id, actor_id, occurred_at))


# Replies point to the thread root; a leading mention can identify the author
# of a reply being answered.
user_id_by_handle = {
    str(user["handle"]).lstrip("@").lower(): user["_id"]
    for user in users
    if user.get("handle") and user.get("_id")
}
thread_authors = {}
for item in comments:
    root_id = item.get("parentComment") or item["_id"]
    thread_authors.setdefault(root_id, set()).add(item.get("authorId"))


def answered_author(reply, root):
    match = re.match(r"\s*@([A-Za-z0-9_]+)", str(reply.get("text") or ""))
    mentioned = user_id_by_handle.get(match.group(1).lower()) if match else None
    if mentioned and mentioned in thread_authors.get(root["_id"], ()):
        return mentioned
    return root.get("authorId")


for reply in comments:
    root = comments_by_id.get(reply.get("parentComment")) if reply.get("parentComment") else None
    post = posts_by_id.get(reply.get("postId"))
    if not root or not post or root.get("postId") != reply.get("postId"):
        continue
    recipient_id = answered_author(reply, root)
    if not is_published(post) or not is_active_user(recipient_id) or not is_active_user(reply.get("authorId")):
        continue
    if recipient_id == reply.get("authorId"):
        continue
    add(
        "replies",
        "replies",
        {"kind": "reply", "postId": post["_id"], "commentId": root["_id"], "replyId": reply["_id"]},
        EVENT_TEXT["reply"],
        recipient_id,
        reply["authorId"],
        reply.get("createdAt") or post.get("publishedAt"),
    )

# subscriptions: followed authors
for follower_id, followed in following_of.items():
    if not is_active_user(follower_id):
        continue
    for post in posts:
        if post.get("authorId") not in followed or post.get("authorId") == follower_id:
            continue
        if (post.get("container") or {}).get("type") == "forum" or not can_see(follower_id, post):
            continue
        add(
            "subscriptions",
            "subscriptions",
            {"kind": "post", "postId": post["_id"]},
            EVENT_TEXT["follow"],
            follower_id,
            post["authorId"],
            post.get("publishedAt"),
        )

# subscriptions: posts inside lists the user owns or saved
lists_by_user = {}
for user_list in user_lists:
    if user_list.get("createdByUserId"):
        lists_by_user.setdefault(user_list["createdByUserId"], set()).add(user_list["_id"])
lists_by_id = {user_list["_id"]: user_list for user_list in user_lists if user_list.get("_id")}
for saved in saved_lists:
    # Same rule as the Node generator: a saved list only counts while it is public.
    if (lists_by_id.get(saved.get("listId")) or {}).get("visibility") == "public":
        lists_by_user.setdefault(saved.get("userId"), set()).add(saved.get("listId"))
post_ids_by_list = {}
for list_post in list_posts:
    post_ids_by_list.setdefault(list_post.get("listId"), set()).add(list_post.get("postId"))
for user_id, list_ids in lists_by_user.items():
    if not is_active_user(user_id):
        continue
    seen = set()
    for list_id in list_ids:
        for post_id in post_ids_by_list.get(list_id, ()):
            post = posts_by_id.get(post_id)
            if not post or post_id in seen or post.get("authorId") == user_id or not can_see(user_id, post):
                continue
            seen.add(post_id)
            add(
                "subscriptions",
                "subscriptions",
                {"kind": "post", "postId": post_id},
                EVENT_TEXT["list"],
                user_id,
                post["authorId"],
                post.get("publishedAt"),
            )

# mentions: real "@handle" occurrences in post text
user_by_handle = {
    str(user["handle"]).lstrip("@").lower(): user["_id"]
    for user in ACTIVE_USERS.values()
    if user.get("handle")
}
for post in posts:
    if not is_published(post) or not is_active_user(post.get("authorId")):
        continue
    mentioned = {
        user_by_handle.get(handle.lower())
        for handle in re.findall(r"@([A-Za-z0-9_]+)", str(post.get("text") or ""))
    }
    for recipient_id in sorted(recipient for recipient in mentioned if recipient):
        if recipient_id == post["authorId"] or not can_see(recipient_id, post):
            continue
        add(
            "mentions",
            "mentions",
            {"kind": "post", "postId": post["_id"]},
            EVENT_TEXT["mention"],
            recipient_id,
            post["authorId"],
            post.get("publishedAt"),
        )

# forums: new post in a forum, sent to another active member
for post in posts:
    container = post.get("container") or {}
    if container.get("type") != "forum" or not is_published(post) or not is_active_user(post.get("authorId")):
        continue
    members = members_by_forum.get(container.get("id"))
    if not members or post["authorId"] not in members:
        continue
    for recipient_id in members:
        if recipient_id == post["authorId"] or not is_active_user(recipient_id):
            continue
        add(
            "forums",
            "forums",
            {"kind": "post", "postId": post["_id"]},
            F.helpers.array_element(EVENT_TEXT["forums"]),
            recipient_id,
            post["authorId"],
            post.get("publishedAt"),
        )

# weighted draw without replacement
TYPE_WEIGHTS = ["subscriptions", "subscriptions", "subscriptions", "replies", "replies", "mentions", "forums"]
results = []
while len(results) < N:
    available = [type_ for type_ in TYPE_WEIGHTS if pools[type_]]
    if not available:
        break
    type_ = F.helpers.array_element(available)
    index = F.number.int(min=0, max=len(pools[type_]) - 1)
    build = pools[type_].pop(index)
    results.append(build())

if len(results) < N:
    write_stderr(f"Only {len(results)} of {N} notifications could be built from the existing relationships.\n")
counts = {}
for notification in results:
    counts[notification["type"]] = counts.get(notification["type"], 0) + 1
write_stderr(f"Notification types: {counts}\n")

write_stdout(dumps(results))
