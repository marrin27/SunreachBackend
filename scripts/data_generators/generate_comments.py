"""generate_comments.py - plausible comment records (two levels: root + replies).

A reply to a reply is stored as another direct reply of the root comment
(`parentComment` is always the root) whose text starts with an "@handle"
mention of the user being answered.

Usage:
  python generate_comments.py [count] [postsJsonPath] [usersJsonPath] > output.json
  python generate_comments.py 60 posts.json users.json > post-comments.json

Only PUBLISHED posts get comments; the script aborts instead of inventing ids.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import arg, console_error, js_parse_int, js_slice, js_truthy, random_hex_id, setup_io, to_iso, write_stdout
from jsutil import js_round as round_js

setup_io()

TARGET_COUNT = js_parse_int(arg(0, "50"), 10)
POSTS_PATH = arg(1, "posts.json")
USERS_PATH = arg(2, "users.json")

posts = read_json(POSTS_PATH)
users = read_json(USERS_PATH)

# Fail loudly instead of inventing ids that would not exist in the other collections.
if not isinstance(posts, list) or not isinstance(users, list):
    console_error(f'Could not load "{POSTS_PATH}" and/or "{USERS_PATH}" (resolved against {os.getcwd()}).')
    sys.exit(1)

# Older seed posts may omit status; treat those as published for compatibility.
POST_IDS = [p.get("_id") for p in posts if not js_truthy(p.get("status")) or p.get("status") == "published"]
USER_IDS = [u.get("_id") for u in users if js_truthy(u.get("_id"))]
MENTION_BY_USER_ID = {
    u.get("_id"): "@" + str(u.get("handle")).lstrip("@")
    for u in users
    if js_truthy(u.get("_id")) and js_truthy(u.get("handle"))
}

if not POST_IDS or not USER_IDS:
    console_error("Need at least one published post and one user to generate comments.")
    sys.exit(1)

# Root-level comment openers, spanning questions, reactions, added context and mild pushback.
ROOT_TEMPLATES = [
    (
        "Worth noting: the draft includes binding efficiency targets. That could "
        "reshape utility investment plans for next year."
    ),
    "Did any country push back? If Germany is dragging its feet, this won\u2019t get past the headline.",
    "Link to the working paper with the regional impact breakdown.",
    "Added a collaborative map with the stops still running and the shuttle bus reinforcements.",
    "Good summary. It\u2019s important they clarify the extra budget for tree pits.",
    "Really like the emergency-clause approach here. Curious how the trigger actually gets measured.",
    "Good coverage. Any estimate of how much the bill will go up under the new cap?",
    "Anyone know how many shuttle buses they\u2019re actually adding? Rush hour is already a mess.",
    "In our neighborhood the real issue isn\u2019t drainage, it\u2019s the lack of trees in the new developments.",
    "This matches what we heard at the community meeting last week \u2014 good to see it confirmed.",
    "Does this apply to existing contracts too, or only new ones signed after the announcement?",
    "Sharing a quick form so residents can report outages directly \u2014 opening it up at 10am.",
    "The pilot program starts in three critical nodes. We\u2019ll share startup metrics as they come in.",
    "Uploading a CSV with the import scenarios. Includes assumptions and sources.",
    "Reminder that the review board meets again next Thursday \u2014 public comment is open until then.",
    "Can someone confirm whether this covers the northern routes as well?",
]

# Reply templates - phrased so they read naturally as a response to a parent comment.
REPLY_TEMPLATES = [
    "We\u2019re updating the live spreadsheet with expected consumption by country.",
    (
        "Distributors are already requesting an urgent briefing to understand how "
        "to report the new cap."
    ),
    "If they lock in a quarterly review, every regional energy budget will need a rewrite.",
    "Poland asked for a safeguard for heavy industry. Germany signed on once the audit clause was added.",
    "There\u2019s a public tracking board running now. We added questions about the rate impact.",
    "Confirmed the reinforcements include overnight lines during the closure. Map is updated.",
    "It depends on the region \u2014 areas with more renewables benefit more from the cap.",
    "The draft says it triggers off a blended spot-and-futures index. Not trivial to model.",
    "Budget includes a line item for replacing empty tree pits \u2014 that wasn\u2019t in the previous plan.",
    "That matches what I heard too, though the timeline seems optimistic.",
    (
        "Good question \u2014 I don\u2019t think that\u2019s been clarified yet, might be "
        "worth asking at the next session."
    ),
    "From what I can tell, yes, it applies retroactively but only starting next billing cycle.",
    "Following up on this: the working group posted their notes, worth a read.",
    "Same here, been tracking this for weeks and the numbers keep shifting.",
]


def base_post_timestamp():
    return F.date.between(from_="2024-09-01T00:00:00.000Z", to="2024-11-01T00:00:00.000Z")


def likes_for_depth(depth):
    # Root comments get the widest range; replies taper off the deeper they go.
    ranges = [
        [10, 250],  # root
        [5, 90],  # depth 1 reply
        [2, 40],  # depth 2 reply
    ]
    lo, hi = ranges[min(depth, len(ranges) - 1)]
    return F.number.int(min=lo, max=hi)


def with_mention(text, user_id):
    mention = MENTION_BY_USER_ID.get(user_id) if user_id else None
    return f"{mention} {text}" if mention else text


def make_comment(post_id, parent_comment, depth, timestamp, mention_user_id=None):
    likes = likes_for_depth(depth)
    dislikes = F.number.int(min=0, max=max(1, round_js(likes * 0.08)))
    record = {
        "_id": random_hex_id(24),
        "parentComment": parent_comment,
        "text": with_mention(
            F.helpers.array_element(ROOT_TEMPLATES if depth == 0 else REPLY_TEMPLATES),
            mention_user_id,
        ),
        "likes": likes,
        "dislikes": dislikes,
        "createdAt": to_iso(timestamp),
        "updatedAt": to_iso(timestamp),
        "postId": post_id,
        "authorId": F.helpers.array_element(USER_IDS),
    }
    # isVerified only ever appears as true in the real data - never as false.
    if F.datatype.boolean(0.06):
        record["isVerified"] = True
    return record


def make_thread(post_id, post_base_date, max_depth):
    thread = []
    cursor = post_base_date + F.number.int(min=3, max=20) * 60000

    root = make_comment(post_id, None, 0, cursor)
    thread.append(root)

    # Number of direct replies to this root comment.
    reply_count = F.number.int(min=0, max=5)
    last_parent_for_nesting = root

    for _ in range(reply_count):
        cursor = cursor + F.number.int(min=1, max=8) * 60000
        reply = make_comment(post_id, root["_id"], 1, cursor)
        thread.append(reply)
        last_parent_for_nesting = reply

        # Answer a reply as another reply of the root, mentioning the author answered.
        if max_depth > 1 and F.datatype.boolean(0.25):
            cursor = cursor + F.number.int(min=1, max=6) * 60000
            nested = make_comment(
                post_id,
                root["_id"],
                2,
                cursor,
                last_parent_for_nesting["authorId"],
            )
            thread.append(nested)

    return thread


all_comments = []
posts_pool = list(POST_IDS)

while len(all_comments) < TARGET_COUNT and len(posts_pool) > 0:
    # Pick a post to comment on; some posts end up with zero comments simply
    # by not being picked, which is itself a useful test case.
    idx = F.number.int(min=0, max=len(posts_pool) - 1)
    post_id = posts_pool[idx]
    post_base_date = base_post_timestamp()

    # Number of separate root-level threads on this post.
    thread_count = F.number.int(min=1, max=3)
    for _ in range(thread_count):
        thread = make_thread(post_id, post_base_date, 2)
        all_comments.extend(thread)
        if len(all_comments) >= TARGET_COUNT:
            break

    # Remove the post sometimes so not every post gets hit repeatedly, but
    # allow revisiting occasionally to build a few "busy" threads.
    if F.datatype.boolean(0.7):
        del posts_pool[idx]

write_stdout(dumps(js_slice(all_comments, 0, TARGET_COUNT)))
