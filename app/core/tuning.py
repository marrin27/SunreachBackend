"""Tunable constants of the API.

Edit this file to change limits and sizes without searching the code base.
Deployment settings (secrets, URLs, token lifetimes, rate limit) are not
here: they live in `.env` and are read by `app/core/config.py`.
"""

# --- Pagination -----------------------------------------------------------

# Largest `limit` any list endpoint accepts. Requests above it are rejected
# with a validation error, so keep the frontend `PAGE_LIMITS` at or below it.
MAX_PAGE_LIMIT = 50

# --- Comments -------------------------------------------------------------

# Parent comments included in a post detail response.
PARENT_COMMENTS_PREVIEW_LIMIT = 10
# Replies included under each parent comment in a preview.
REPLIES_PREVIEW_LIMIT = 3
# Most replies returned when a thread is opened on a specific reply
# (`GET .../comments/{commentId}?replyId=...`, used by notification links).
FOCUSED_REPLIES_LIMIT = 50

# Most direct replies of one comment whose own replies are included in the
# thread. Replies to replies beyond this many branches are not listed.
MAX_THREAD_BRANCHES = 200
# Most nesting levels followed when climbing from a comment to its thread root.
MAX_THREAD_DEPTH = 10

# --- Topics ---------------------------------------------------------------

# Shortest word that can become a topic keyword.
TOPIC_KEYWORD_MIN_LENGTH = 4
# Most keywords extracted from one post.
TOPIC_MAX_KEYWORDS = 6
# Candidate posts read when filling a topic.
TOPIC_FILL_POOL_SIZE = 100

# --- Users ----------------------------------------------------------------

# Recent news included in a user profile summary.
RECENT_NEWS_LIMIT = 10

# --- News reputation ------------------------------------------------------

# Valid score range.
REPUTATION_SCORE_MIN = 0
REPUTATION_SCORE_MAX = 120
# Upper bounds of the "false" and "disputed" categories (placeholder values).
REPUTATION_FALSE_MAX = 30
REPUTATION_DISPUTED_MAX = 75

# --- Forums ---------------------------------------------------------------

# Members included in each forum of a list, discovery or search response.
FORUM_MEMBER_PREVIEW_LIMIT = 5
# Members included when one forum is opened in detail.
FORUM_DETAIL_MEMBER_LIMIT = 100
