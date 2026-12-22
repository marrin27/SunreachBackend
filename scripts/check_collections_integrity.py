#!/usr/bin/env python3
"""check_collections_integrity.py - referential-integrity check over ./collections/*.json.

Prints one line per relation (OK/FAIL, total, unresolved) and exits 1 if any
relation has unresolved references.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_generators"))

from json_io import dumps_compact, parse_json  # noqa: E402
from jsutil import console_log, js_str, js_truthy, setup_io  # noqa: E402


def read_json(p):
    with open(p, "rb") as fh:
        b = fh.read()
    if len(b) >= 2 and b[0] == 0xFF and b[1] == 0xFE:
        s = b[: len(b) // 2 * 2].decode("utf-16-le", errors="replace")
    elif len(b) >= 2 and b[0] == 0xFE and b[1] == 0xFF:
        s = b[2 : 2 + (len(b) - 2) // 2 * 2].decode("utf-16-be", errors="replace")
    else:
        s = b.decode("utf-8", errors="replace")
    if s.startswith("\ufeff"):
        s = s[1:]
    return parse_json(s)


def id_val(v):
    # Accept MongoDB Extended JSON ids as well as plain string/ObjectId values.
    if isinstance(v, dict) and "$oid" in v:
        return v["$oid"]
    return v


def sid(v):
    return None if v is None else js_str(id_val(v))


def _and_path(obj, key):
    """`obj && obj[key]`: returns obj itself when it is falsy, like JS."""
    if not js_truthy(obj):
        return obj
    return obj.get(key) if isinstance(obj, dict) else None


def main():
    directory = os.path.abspath(os.path.join(os.getcwd(), "collections"))
    names = [
        "users",
        "forums",
        "posts",
        "post_comments",
        "post_interactions",
        "user_lists",
        "list_posts",
        "saved_lists",
        "follows",
        "forum_memberships",
        "notifications",
        "reports",
        "trends",
        "user_settings",
    ]
    data = {}
    for n in names:
        p = os.path.join(directory, n + ".json")
        data[n] = read_json(p) if os.path.exists(p) else []

    def ids(name):
        return {s for s in (sid(x.get("_id")) for x in data[name]) if s}

    user_ids, forum_ids, post_ids = ids("users"), ids("forums"), ids("posts")
    comment_ids, list_ids = ids("post_comments"), ids("user_lists")

    checks = []

    def add(label, arr, field_fn, ok_fn):
        unresolved = 0
        examples = []
        for item in arr:
            v = field_fn(item)
            if not ok_fn(v, item):
                unresolved += 1
                if len(examples) < 3:
                    examples.append({"_id": sid(item.get("_id")), "ref": sid(v)})
        checks.append({"relation": label, "total": len(arr), "unresolved": unresolved, "examples": examples})

    g = lambda k: lambda x: x.get(k)  # noqa: E731

    add("users._id present", data["users"], g("_id"), lambda v, i: sid(v) is not None)
    add("forums._id present", data["forums"], g("_id"), lambda v, i: sid(v) is not None)
    add(
        "forums.createdByUserId -> users._id (if present)",
        data["forums"],
        g("createdByUserId"),
        lambda v, item: sid(v) in user_ids if "createdByUserId" in item else True,
    )
    add("posts.authorId -> users._id", data["posts"], g("authorId"), lambda v, i: sid(v) in user_ids)

    def container_ok(v, item):
        t = _and_path(item.get("container"), "type")
        if t == "user":
            return sid(v) in user_ids
        if t == "forum":
            return sid(v) in forum_ids
        return False

    add(
        "posts.container.id -> users|forums by type",
        data["posts"],
        lambda x: _and_path(x.get("container"), "id"),
        container_ok,
    )
    add("post_comments.postId -> posts._id", data["post_comments"], g("postId"), lambda v, i: sid(v) in post_ids)
    add("post_comments.authorId -> users._id", data["post_comments"], g("authorId"), lambda v, i: sid(v) in user_ids)
    add(
        "post_comments.parentComment -> post_comments._id|null",
        data["post_comments"],
        g("parentComment"),
        lambda v, i: v is None or sid(v) in comment_ids,
    )
    add(
        "post_interactions.postId -> posts._id", data["post_interactions"], g("postId"), lambda v, i: sid(v) in post_ids
    )
    add(
        "post_interactions.userId -> users._id", data["post_interactions"], g("userId"), lambda v, i: sid(v) in user_ids
    )
    add(
        "user_lists.createdByUserId -> users._id",
        data["user_lists"],
        g("createdByUserId"),
        lambda v, i: sid(v) in user_ids,
    )
    add("list_posts.listId -> user_lists._id", data["list_posts"], g("listId"), lambda v, i: sid(v) in list_ids)
    add("list_posts.postId -> posts._id", data["list_posts"], g("postId"), lambda v, i: sid(v) in post_ids)
    add(
        "list_posts.addedByUserId -> users._id", data["list_posts"], g("addedByUserId"), lambda v, i: sid(v) in user_ids
    )
    add("saved_lists.userId -> users._id", data["saved_lists"], g("userId"), lambda v, i: sid(v) in user_ids)
    add("saved_lists.listId -> user_lists._id", data["saved_lists"], g("listId"), lambda v, i: sid(v) in list_ids)
    add("follows.followerId -> users._id", data["follows"], g("followerId"), lambda v, i: sid(v) in user_ids)
    add("follows.followedId -> users._id", data["follows"], g("followedId"), lambda v, i: sid(v) in user_ids)
    add(
        "forum_memberships.userId -> users._id", data["forum_memberships"], g("userId"), lambda v, i: sid(v) in user_ids
    )
    add(
        "forum_memberships.forumId -> forums._id",
        data["forum_memberships"],
        g("forumId"),
        lambda v, i: sid(v) in forum_ids,
    )
    add(
        "notifications.recipientId -> users._id",
        data["notifications"],
        g("recipientId"),
        lambda v, i: sid(v) in user_ids,
    )
    add(
        "notifications.actorId -> users._id|null",
        data["notifications"],
        g("actorId"),
        lambda v, i: v is None or sid(v) in user_ids,
    )

    def source_has(item, key):
        s = item.get("source")
        return js_truthy(s) and isinstance(s, dict) and key in s

    for key, label, pool in (
        ("postId", "notifications.source.postId -> posts._id (when present)", post_ids),
        ("commentId", "notifications.source.commentId -> post_comments._id (when present)", comment_ids),
        ("replyId", "notifications.source.replyId -> post_comments._id (when present)", comment_ids),
    ):
        add(
            label,
            data["notifications"],
            (lambda k: lambda x: _and_path(x.get("source"), k))(key),
            (lambda k, p: lambda v, item: True if not source_has(item, k) else sid(v) in p)(key, pool),
        )

    # reports: handle observed schema (userId/postId/commentId) and possible targetType/targetId forms
    add(
        "reports.userId|reporterId -> users._id (when present)",
        data["reports"],
        lambda x: x.get("userId") if x.get("userId") is not None else x.get("reporterId"),
        lambda v, item: sid(v) in user_ids if ("userId" in item or "reporterId" in item) else True,
    )
    add(
        "reports.postId -> posts._id (when present)",
        data["reports"],
        g("postId"),
        lambda v, item: sid(v) in post_ids if "postId" in item else True,
    )
    add(
        "reports.commentId -> post_comments._id (when present)",
        data["reports"],
        g("commentId"),
        lambda v, item: sid(v) in comment_ids if "commentId" in item else True,
    )
    add(
        "reports.reportedUserId -> users._id (when present)",
        data["reports"],
        g("reportedUserId"),
        lambda v, item: sid(v) in user_ids if "reportedUserId" in item else True,
    )
    add(
        "reports.forumId -> forums._id (when present)",
        data["reports"],
        g("forumId"),
        lambda v, item: sid(v) in forum_ids if "forumId" in item else True,
    )

    def target_ok(item, _unused=None):
        if "targetType" not in item and "targetId" not in item:
            return True
        t = item.get("targetType")
        tid = sid(item.get("targetId"))
        if t == "post":
            return tid in post_ids
        if t == "comment":
            return tid in comment_ids
        if t in ("user", "profile"):
            return tid in user_ids
        if t == "forum":
            return tid in forum_ids
        return False

    add(
        "reports.target post/comment/user/forum by targetType/targetId (if present)",
        data["reports"],
        lambda x: x,
        lambda item, _i: target_ok(item),
    )
    add("user_settings.userId -> users._id", data["user_settings"], g("userId"), lambda v, i: sid(v) in user_ids)
    add("trends._id present", data["trends"], g("_id"), lambda v, i: sid(v) is not None)

    # notifications must reference REAL documents that are consistent with each other
    posts_by_id = {sid(post.get("_id")): post for post in data["posts"]}
    comments_by_id = {sid(comment.get("_id")): comment for comment in data["post_comments"]}
    users_by_id = {sid(user.get("_id")): user for user in data["users"]}
    thread_authors = {}
    for comment in data["post_comments"]:
        root_id = sid(comment.get("parentComment")) or sid(comment.get("_id"))
        thread_authors.setdefault(root_id, set()).add(sid(comment.get("authorId")))
    active_members = {
        (sid(membership.get("forumId")), sid(membership.get("userId")))
        for membership in data["forum_memberships"]
        if membership.get("status") == "active"
    }

    def source_post(notification):
        return posts_by_id.get(sid(_and_path(notification.get("source"), "postId")))

    def post_ok(notification):
        post = source_post(notification)
        return post is not None and (not post.get("status") or post.get("status") == "published")

    def actor_ok(notification):
        actor_id = sid(notification.get("actorId"))
        if actor_id is None or actor_id == sid(notification.get("recipientId")):
            return False
        post = source_post(notification)
        if post is None:
            return False
        if notification.get("type") == "replies":
            reply = comments_by_id.get(sid(_and_path(notification.get("source"), "replyId")))
            return reply is not None and sid(reply.get("authorId")) == actor_id
        return sid(post.get("authorId")) == actor_id

    def recipient_ok(root, reply, notification):
        recipient_id = sid(notification.get("recipientId"))
        root_author_id = sid(root.get("authorId"))
        if recipient_id == root_author_id:
            return True

        user = users_by_id.get(recipient_id) or {}
        handle = str(user.get("handle") or "").lstrip("@").lower()
        text_tokens = str(reply.get("text") or "").lstrip().split(maxsplit=1)
        mentioned_handle = text_tokens[0].lower() if text_tokens else ""
        return (
            bool(handle)
            and mentioned_handle == "@" + handle
            and recipient_id in thread_authors.get(sid(root.get("_id")), ())
        )

    def reply_ok(notification):
        if notification.get("type") != "replies":
            return True
        source = notification.get("source") or {}
        root = comments_by_id.get(sid(source.get("commentId")))
        reply = comments_by_id.get(sid(source.get("replyId")))
        post = source_post(notification)
        return (
            root is not None
            and reply is not None
            and post is not None
            and sid(reply.get("parentComment")) == sid(root.get("_id"))
            and sid(root.get("postId")) == sid(post.get("_id")) == sid(reply.get("postId"))
            and recipient_ok(root, reply, notification)
        )

    def forum_ok(notification):
        if notification.get("type") != "forums":
            return True
        post = source_post(notification)
        container = (post or {}).get("container") or {}
        forum_id = sid(container.get("id"))
        return (
            container.get("type") == "forum"
            and (forum_id, sid(notification.get("recipientId"))) in active_members
            and (forum_id, sid(notification.get("actorId"))) in active_members
        )

    add(
        "notifications.source.postId -> a published post",
        data["notifications"],
        lambda item: item,
        lambda notification, _item: post_ok(notification),
    )
    add(
        "notifications.actorId -> the post author (the reply author for replies)",
        data["notifications"],
        lambda item: item,
        lambda notification, _item: actor_ok(notification),
    )
    add(
        "notifications replies -> root comment and reply of the SAME post, recipient = user answered",
        data["notifications"],
        lambda item: item,
        lambda notification, _item: reply_ok(notification),
    )
    add(
        "notifications forums -> forum post, recipient and actor are active members",
        data["notifications"],
        lambda item: item,
        lambda notification, _item: forum_ok(notification),
    )

    # data rules documented in collections/DATA_GUIDE.md
    def is_active_user(user_id):
        return (users_by_id.get(sid(user_id)) or {}).get("isActive") is not False and sid(user_id) in users_by_id

    add(
        "notifications.actorId -> active user (required)",
        data["notifications"],
        g("actorId"),
        lambda v, i: bool(v) and is_active_user(v),
    )
    add(
        "notifications.recipientId -> active user (required)",
        data["notifications"],
        g("recipientId"),
        lambda v, i: bool(v) and is_active_user(v),
    )
    handle_counts = {}
    for user in data["users"]:
        handle = str(user.get("handle") or "").lstrip("@").lower()
        if handle:
            handle_counts[handle] = handle_counts.get(handle, 0) + 1
    add(
        "users.handle is unique (case-insensitive)",
        data["users"],
        g("handle"),
        lambda v, i: not v or handle_counts.get(str(v).lstrip("@").lower()) == 1,
    )
    comments_by_id_all = {sid(c.get("_id")): c for c in data["post_comments"]}
    add(
        "post_comments.parentComment -> a comment of the SAME post",
        data["post_comments"],
        g("parentComment"),
        lambda v, i: v is None
        or sid((comments_by_id_all.get(sid(v)) or {}).get("postId")) == sid(i.get("postId")),
    )
    add(
        "forum posts -> author is an active member and an active user",
        [p for p in data["posts"] if (p.get("container") or {}).get("type") == "forum"],
        g("authorId"),
        lambda v, i: (sid(i["container"].get("id")), sid(v)) in active_members and is_active_user(v),
    )
    add(
        "trends.voices -> real user handles",
        data["trends"],
        g("voices"),
        lambda v, i: not isinstance(v, list) or all(str(h).lstrip("@").lower() in handle_counts for h in v),
    )

    has_unresolved = False
    for c in checks:
        status = "FAIL" if c["unresolved"] else "OK"
        if c["unresolved"]:
            has_unresolved = True
        console_log(f"{status}\t{c['relation']}\t{c['unresolved']}/{c['total']}")
        if c["unresolved"]:
            for ex in c["examples"]:
                console_log(f"  example: {dumps_compact(ex)}")
    return 1 if has_unresolved else 0


if __name__ == "__main__":
    setup_io()
    sys.exit(main())
