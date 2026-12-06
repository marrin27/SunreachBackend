"""generate_notifications.py - plausible notification records for Sunreach.

Each notification type is built from real relationships:
- "replies": recipient is the actual author of the parent comment replied to;
- "subscriptions" / "mentions": random published post + random recipient, no actor;
- "forums": only for posts whose container.type is "forum"; actor is another
  active member of that forum.

Usage:
  python generate_notifications.py [count] [postsJsonPath] [usersJsonPath] [commentsJsonPath] [membershipsJsonPath] > notifications.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import arg, js_parse_int, js_truthy, random_hex_id, setup_io, write_stdout

setup_io()

N = js_parse_int(arg(0, '30'), 10)
POSTS_PATH = arg(1, 'posts.json')
USERS_PATH = arg(2, 'users.json')
COMMENTS_PATH = arg(3, 'post_comments.json')
MEMBERSHIPS_PATH = arg(4, 'forum_memberships.json')

posts = read_json(POSTS_PATH) or []
users = read_json(USERS_PATH) or []
comments = read_json(COMMENTS_PATH) or []
memberships = read_json(MEMBERSHIPS_PATH) or []


def _published(p):
    # Older seed posts may omit status; preserve their historical published default.
    return not js_truthy(p.get('status')) or p.get('status') == 'published'


PUBLISHED_POST_IDS = [f.get('_id') for f in posts if _published(f)]
USER_IDS = [u.get('_id') for u in users if u.get('isActive') is not False and js_truthy(u.get('_id'))]
FORUM_POSTS = [
    f for f in posts
    if js_truthy(f.get('container')) and f['container'].get('type') == 'forum' and _published(f)]

comments_by_id = {c.get('_id'): c for c in comments}
REPLY_COMMENTS = [c for c in comments if js_truthy(c.get('parentComment')) and c['parentComment'] in comments_by_id]

memberships_by_forum = {}
for m in memberships:
    if m.get('status') != 'active':
        continue  # only active members receive/trigger forum notifications
    memberships_by_forum.setdefault(m.get('forumId'), []).append(m.get('userId'))

EVENT_TEXT = {
    'subscriptions': ['New post', 'New post in your list'],
    'replies': ['Replied to your comment'],
    'mentions': ['Mentioned you in a post'],
    'forums': ['New update in your forum', 'New notice in your forum', 'New thread in your forum'],
}

posts_by_id = {p.get('_id'): p for p in posts}


def post_occurred_at(id_):
    if js_truthy(id_) and id_ in posts_by_id:
        value = posts_by_id[id_].get('publishedAt')
        return value  # publishedAt ?? null
    return None


def make_reply_notification():
    reply = F.helpers.array_element(REPLY_COMMENTS)
    parent = comments_by_id.get(reply['parentComment'])
    if not parent or parent.get('authorId') == reply.get('authorId'):
        return None  # skip self-replies
    occurred_at = post_occurred_at(reply.get('postId'))
    return {
        '_id': random_hex_id(24),
        'source': {
            'kind': 'reply',
            'postId': reply.get('postId'),
            'commentId': parent['_id'],
            'replyId': reply['_id'],
        },
        'type': 'replies',
        'eventText': F.helpers.array_element(EVENT_TEXT['replies']),
        'recipientId': parent.get('authorId'),
        'actorId': None,
        'occurredAt': occurred_at,
    }


def make_post_notification(type_):
    post_id = F.helpers.array_element(PUBLISHED_POST_IDS)
    occurred_at = post_occurred_at(post_id)
    return {
        '_id': random_hex_id(24),
        'source': {'kind': 'post', 'postId': post_id},
        'type': type_,
        'eventText': F.helpers.array_element(EVENT_TEXT[type_]),
        'recipientId': F.helpers.array_element(USER_IDS),
        'actorId': None,
        'occurredAt': occurred_at,
    }


def make_forum_notification():
    if not FORUM_POSTS:
        return None
    post = F.helpers.array_element(FORUM_POSTS)
    forum_id = post['container'].get('id')
    forum_members = memberships_by_forum.get(forum_id)
    recipient_id = (F.helpers.array_element(forum_members)
                    if forum_members and len(forum_members) > 0
                    else F.helpers.array_element(USER_IDS))
    if forum_members and len(forum_members) > 1:
        actor_id = F.helpers.array_element([i for i in forum_members if i != recipient_id])
    else:
        actor_id = F.helpers.array_element([i for i in USER_IDS if i != recipient_id])
    if not js_truthy(actor_id):
        actor_id = F.helpers.array_element(USER_IDS)
    occurred_at = post_occurred_at(post.get('_id'))

    return {
        '_id': random_hex_id(24),
        'source': {'kind': 'post', 'postId': post.get('_id')},
        'type': 'forums',
        'eventText': F.helpers.array_element(EVENT_TEXT['forums']),
        'recipientId': recipient_id,
        'actorId': actor_id,
        'occurredAt': occurred_at,
    }


TYPE_WEIGHTS = ['subscriptions', 'subscriptions', 'subscriptions', 'replies', 'replies', 'mentions', 'forums']

results = []
attempts = 0
MAX_ATTEMPTS = N * 20

while len(results) < N and attempts < MAX_ATTEMPTS:
    attempts += 1
    type_ = F.helpers.array_element(TYPE_WEIGHTS)
    if type_ == 'replies':
        record = make_reply_notification()
    elif type_ == 'forums':
        record = make_forum_notification()
    else:
        record = make_post_notification(type_)

    if record:
        results.append(record)

write_stdout(dumps(results))
