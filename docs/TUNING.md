# Tunable constants (backend)

Edit `app/core/tuning.py` to change limits without searching the code base.

| Constant | What it controls |
| --- | --- |
| `MAX_PAGE_LIMIT` | Largest `limit` any list endpoint accepts. Keep the frontend `PAGE_LIMITS` at or below it. |
| `PARENT_COMMENTS_PREVIEW_LIMIT` | Parent comments included in a post detail response. |
| `REPLIES_PREVIEW_LIMIT` | Replies included under each parent comment in a preview. |
| `FOCUSED_REPLIES_LIMIT` | Most replies returned when a thread is opened on a specific reply (notification links). |
| `MAX_THREAD_BRANCHES` | Direct replies whose own replies are included in a thread. |
| `MAX_THREAD_DEPTH` | Nesting levels followed when climbing to a thread root. |
| `TOPIC_KEYWORD_MIN_LENGTH`, `TOPIC_MAX_KEYWORDS`, `TOPIC_FILL_POOL_SIZE` | Topic extraction. |
| `RECENT_NEWS_LIMIT` | Recent news in a user profile summary. |
| `FORUM_MEMBER_PREVIEW_LIMIT` | Members included in each forum of a list, discovery or search response. |
| `FORUM_DETAIL_MEMBER_LIMIT` | Members included when one forum is opened in detail. |
| `REPUTATION_*` | News reputation score range and category boundaries. |

Deployment settings (secrets, URLs, token lifetimes, rate limit) live in `.env`
and are read by `app/core/config.py`. The frontend equivalents are described in
its own `docs/TUNING.md`.
