"""generate_posts.py - plausible post ("news" + "opinion") records for Sunreach.

Usage:
  python generate_posts.py [count] [usersJsonPath] [forumsJsonPath] [membershipsJsonPath] > output.json
  python generate_posts.py 40 users.json forums.json forum_memberships.json > posts.json

Run it AFTER generate_users, generate_forums and generate_forum_memberships.

Authorship rules (same ones the backend enforces when a post is created):
- a post inside a forum is authored by an ACTIVE member of that forum;
- ~30% of the posts are "opinion" posts (no media, no pages).

Media (optional env vars, see media_registry.py): MEDIA_JSON, MEDIA_FILES_DIR.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_collection
from jsutil import (
    arg,
    js_parse_int,
    js_round,
    js_to_length,
    random_hex_id,
    random_public_id,
    setup_io,
    to_iso,
    write_stderr,
    write_stdout,
)
from media_registry import create_media_registry, media_attachment

setup_io()

media = create_media_registry()

N = js_parse_int(arg(0, "25"), 10)
USERS_PATH = arg(1, "users.json")
FORUMS_PATH = arg(2, "forums.json")
MEMBERSHIPS_PATH = arg(3, "forum_memberships.json")
OPINION_RATIO = 0.3

ACTIVE_USERS = [u for u in read_collection(USERS_PATH) if u.get("_id") and u.get("isActive") is not False]
USER_IDS = [u["_id"] for u in ACTIVE_USERS]
ACTIVE_USER_IDS = set(USER_IDS)
FORUM_IDS = [f.get("_id") for f in read_collection(FORUMS_PATH) if f.get("_id")]

# forumId -> ids of its active members (active users only).
MEMBERS_BY_FORUM = {}
for m in read_collection(MEMBERSHIPS_PATH):
    if m.get("status") != "active" or m.get("userId") not in ACTIVE_USER_IDS:
        continue
    MEMBERS_BY_FORUM.setdefault(m.get("forumId"), []).append(m["userId"])
FORUM_IDS_WITH_MEMBERS = [i for i in FORUM_IDS if len(MEMBERS_BY_FORUM.get(i) or []) > 0]

# [tone, text] pairs spanning a wide range of post styles/categories.
POST_TEMPLATES = [
    [
        "Breaking",
        "Update | The energy summit in Brussels closes with a preliminary deal to cap gas prices used for power generation. Negotiators say there will be a quarterly review and an emergency clause for winter.",
    ],
    [
        "",
        "McLaren confirms it will keep the Singapore aero package for Austin. Norris said in the press conference the team prefers stability in medium-speed corners over straight-line speed. The garage is already testing a new floor with pressure sensors.",
    ],
    [
        "Context",
        "We just published our special report on short-term rentals: 30 interviews, 12 cross-referenced datasets and interactive visualizations to explain how downtown rents shifted over five years.",
    ],
    [
        "Live Update",
        "Radar update: the cold front is bringing heavy rainfall to the northwest and will push storms further inland overnight. Emergency services are advising against travel on secondary roads.",
    ],
    [
        "Technology",
        "Exclusive: a major platform will test mandatory labels for AI-generated content in Stories. The initial rollout covers 12 countries with live review from regional moderators.",
    ],
    [
        "Culture",
        "The Sounds of the Neighborhood festival adds three more headliners for closing night. Multi-camera streaming and free access to the archive of past sessions will be available.",
    ],
    [
        "Coverage",
        "We are starting hybrid livestream tests from the central press room. Sharing the setup with remote operators and a clean post for local syndication.",
    ],
    [
        "",
        "Pinning the collaborative guide for new alerts. Includes protocols, verification forms and the on-call calendar.",
    ],
    ["", "Afternoon briefing: weather checks with coastal neighborhoods and coverage of alternative transit options."],
    [
        "",
        "Open link to the incident dashboard. Added a collaborative layer with a point of contact for each neighborhood to speed up response.",
    ],
    [
        "",
        "Updated checklist of verified sources for tonight\u2019s coverage. Includes direct links to the shared drive and on-call assignments.",
    ],
    ["", "Sharing an interactive map of neighborhood incidents with layers per district and synced weather alerts."],
    [
        "",
        "Opening the early shift with power-outage tracking. Added a quick form so the community can report when service is restored.",
    ],
    [
        "",
        "Summary of evacuation protocols reviewed with emergency services. Includes links to emergency kits and community radio stations.",
    ],
    [
        "Breaking",
        "Thread | The regional council approves the electricity price adjustment mechanism. Added an interactive infographic showing the impact by region.",
    ],
    ["", "New mobility alert: line 6 is reducing frequency for maintenance. Sharing alternatives and an updated map."],
    [
        "",
        "Live from the citizen coordination center. Local volunteers activate a logistics support network for neighborhoods without power.",
    ],
    [
        "",
        "Opening a collaborative board to collect public questions about the energy plan. Join the shared document and add your questions.",
    ],
    [
        "",
        "Interactive map | How the team adjusted downforce in turn 11. Comparing telemetry from the last two race weekends.",
    ],
    [
        "",
        "The team is testing a new floor with pressure sensors. Sharing a comparative reading of the rear axle versus this morning\u2019s practice session.",
    ],
    [
        "",
        "Updated the incident map with outages expected from the storm. Send geotagged photos through the community app.",
    ],
    ["", "Volunteers confirm branch removal on University Avenue. Stay cautious of deep puddles."],
    [
        "Sports",
        "Photo finish at the regional qualifiers: the home team clinches the final spot with a stoppage-time goal. Full highlights and player reactions below.",
    ],
    [
        "Health",
        "City health services open a free flu-shot clinic this weekend at three community centers. No appointment needed, just bring ID.",
    ],
    [
        "",
        "Housing collective publishes a plain-language guide to tenant rights ahead of the new rent regulations taking effect next month.",
    ],
    [
        "Context",
        "Explainer: what the new zoning proposal actually changes for mid-rise housing near transit corridors, in five bullet points.",
    ],
]

OPINION_TEXTS = [
    "The new bus lane is overdue, but the rollout plan ignores the neighborhoods that depend on line 6 the most.",
    "Unpopular take: free flu shots are the best public-health spend this year and every city should copy the weekend clinics.",
    "Housing policy keeps focusing on supply while enforcement of existing tenant rights stays underfunded.",
    "Local reporting works best when the community can challenge it. Corrections should be as visible as the original story.",
    "The storm response was good, the communication was not. Alerts reached half the affected streets too late.",
    "I would rather read three verified paragraphs than a viral thread with no sources attached.",
    "Congestion charges only work if transit improves first. Doing it in the other order punishes commuters.",
    "The festival lineup is great, but the free archive of past sessions is the real contribution to the neighborhood.",
    "Open data dashboards are only useful when someone maintains them. Abandoned dashboards erode trust faster than no dashboard.",
    "Moderation transparency reports should list what was removed and why, not only how many items were removed.",
    "A four-day week sounds radical until you look at what meetings actually cost every team.",
    "Public libraries remain the most underrated civic infrastructure we have.",
]

PAGE_SENTENCES = [
    "Additional context on the deal: the preliminary text excludes backup plants and opens a special track for critical imports.",
    "Negotiators note the mechanism will trigger on a blended index and require twice-yearly production audits.",
    "Diplomatic sources expect the final document to include an annex with the investment timeline and regional targets.",
    "The updated telemetry shows a two-tenths gain through the final sector compared with the previous session.",
    "Engineers say the new floor design trades a small amount of top speed for stability under braking.",
    "Local authorities confirmed road closures will remain in place until crews finish clearing debris.",
    "The shelter network reports capacity is at roughly 60%, with three more sites opening by the weekend.",
    "Organizers added a second stage to handle overflow crowds after the first lineup announcement.",
    "The dataset includes rental listings from the past five years, cross-referenced with public transit access.",
    "Moderators say the rollout will expand to additional regions once the initial review period ends.",
    "The volunteer network is coordinating supply drop-offs at four locations across the affected districts.",
    "City officials say the review board will publish its findings within the next two weeks.",
]


def random_page_text(index):
    return f"Page {index + 1} | {F.helpers.array_element(PAGE_SENTENCES)}"


LINK_TEMPLATES = [
    [
        "https://energy-agency.example/reports/world-energy-outlook",
        "World Energy Outlook",
        "energy-agency.example",
        "Solar panels under a sunset sky.",
    ],
    [
        "https://health-org.example/publications/seasonal-flu-guidance",
        "Seasonal Flu Guidance",
        "health-org.example",
        "Clinic waiting room with informational posters.",
    ],
    [
        "https://census-bureau.example/housing-report",
        "National Housing Report",
        "census-bureau.example",
        "Aerial view of a residential neighborhood.",
    ],
    [
        "https://weather-service.example/regional-outlook",
        "Regional Weather Outlook",
        "weather-service.example",
        "Satellite image of a storm system.",
    ],
    [
        "https://www.transit-authority.example/service-updates",
        "Service Updates",
        "transit-authority.example",
        "Subway platform with an arriving train.",
    ],
]


def random_timestamp_base():
    return F.date.between(from_="2024-09-01T00:00:00.000Z", to="2024-11-01T00:00:00.000Z")


def stats_for_tier(tier):
    tiers = {
        "small": {
            "likes": [20, 300],
            "commentsRatio": [0.05, 0.12],
            "dislikeRatio": [0.005, 0.03],
            "repostRatio": [0.08, 0.2],
            "viewMultiplier": [8, 20],
        },
        "medium": {
            "likes": [300, 1500],
            "commentsRatio": [0.04, 0.1],
            "dislikeRatio": [0.005, 0.025],
            "repostRatio": [0.1, 0.25],
            "viewMultiplier": [15, 40],
        },
        "large": {
            "likes": [1500, 3000],
            "commentsRatio": [0.04, 0.09],
            "dislikeRatio": [0.005, 0.02],
            "repostRatio": [0.12, 0.3],
            "viewMultiplier": [30, 80],
        },
        "viral": {
            "likes": [3000, 9000],
            "commentsRatio": [0.03, 0.08],
            "dislikeRatio": [0.003, 0.015],
            "repostRatio": [0.15, 0.35],
            "viewMultiplier": [50, 150],
        },
    }
    cfg = tiers[tier]
    likes = F.number.int(min=cfg["likes"][0], max=cfg["likes"][1])
    # Derive the remaining counters from likes so each tier has coherent,
    # realistic engagement ratios rather than unrelated random totals.
    comments = js_round(likes * F.number.float(min=cfg["commentsRatio"][0], max=cfg["commentsRatio"][1]))
    dislikes = js_round(likes * F.number.float(min=cfg["dislikeRatio"][0], max=cfg["dislikeRatio"][1]))
    reposts = js_round(likes * F.number.float(min=cfg["repostRatio"][0], max=cfg["repostRatio"][1]))
    views = js_round(likes * F.number.float(min=cfg["viewMultiplier"][0], max=cfg["viewMultiplier"][1]))
    return {"likes": likes, "dislikes": dislikes, "comments": comments, "reposts": reposts, "views": views}


def random_reputation(base_date):
    # Every generated news post gets a block; pending items may still have a
    # score, while prospective is represented only when the flag is true.
    status = F.helpers.array_element(["verified", "disputed", "developing", "false", "pending"])
    score = None if (status == "pending" and F.datatype.boolean(0.5)) else F.number.int(min=0, max=130)
    updated = F.date.between(from_=base_date, to="2026-09-20T00:00:00.000Z")
    rep = {
        "score": score,
        "status": status,
        "updatedAt": to_iso(updated).replace("Z", "000+00:00", 1),
    }
    if F.datatype.boolean(0.4):
        rep["isProspective"] = True
    return rep


def random_media(count):
    items = []
    used = []  # ids already attached to this post, so it never repeats a file
    for i in range(count):
        is_video = F.datatype.boolean(0.15)
        doc = media.video(exclude=used) if is_video else media.image(exclude=used)
        used.append(doc["id"])
        item = media_attachment(doc, alt=F.lorem.sentence(4) if F.datatype.boolean(0.4) else "")
        # Mirror a quirk seen in the real seed data: the first media item
        # sometimes has no _id while later ones do.
        if not (i == 0 and F.datatype.boolean(0.4)):
            item["_id"] = random_hex_id(24)
        items.append(item)
    return items


def random_links():
    url, title, site_name, image_alt = F.helpers.array_element(LINK_TEMPLATES)
    return [
        {
            "_id": random_hex_id(24),
            "url": url,
            "title": title,
            # link preview image is a backend media object (fixed pool), not an external URL
            "image": media.image()["url"],
            "imageAlt": image_alt,
            "siteName": site_name,
        }
    ]


def random_pages(base_date):
    count = F.number.int(min=1, max=3) if F.datatype.boolean(0.3) else 0
    pages = []
    for i in range(count):
        page_date = to_iso(base_date + (i + 1) * 3 * 60000)
        pages.append(
            {
                "_id": random_hex_id(24),
                "text": random_page_text(i),
                "attachments": {
                    "links": [],
                    "media": random_media(1) if F.datatype.boolean(0.4) else [],
                },
                "tone": "Page",
                "createdAt": page_date,
                "updatedAt": page_date,
                "publishedAt": page_date,
            }
        )
    return pages


def pick_container_and_author():
    """Picks container + author together so a forum post is always written by an
    active member of that forum."""
    # ~30% of posts live inside a forum rather than on the author's own timeline.
    in_forum = len(FORUM_IDS_WITH_MEMBERS) > 0 and F.datatype.boolean(0.3)
    if in_forum:
        forum_id = F.helpers.array_element(FORUM_IDS_WITH_MEMBERS)
        return {
            "authorId": F.helpers.array_element(MEMBERS_BY_FORUM[forum_id]),
            "container": {"type": "forum", "id": forum_id},
        }
    author_id = F.helpers.array_element(USER_IDS)
    return {"authorId": author_id, "container": {"type": "user", "id": author_id}}


def make_opinion():
    base_date = random_timestamp_base()
    picked = pick_container_and_author()
    author_id, container = picked["authorId"], picked["container"]
    tier = F.helpers.array_element(["small", "medium", "large"])

    return {
        "_id": random_hex_id(24),
        "publicId": random_public_id(),
        "type": "opinion",
        "authorId": author_id,
        "container": container,
        "text": F.helpers.array_element(OPINION_TEXTS),
        "attachments": {"links": [], "media": []},
        "stats": stats_for_tier(tier),
        "visibility": {"scope": "forum" if container["type"] == "forum" else "followers"},
        "status": "published",
        "publishedAt": to_iso(base_date),
        "updatedAt": to_iso(base_date),
        "newsData": None,
        "opinionData": {"tone": "Opinion"},
    }


def make_post():
    if F.datatype.boolean(OPINION_RATIO):
        return make_opinion()

    base_date = random_timestamp_base()
    picked = pick_container_and_author()
    author_id, container = picked["authorId"], picked["container"]

    tone, text = F.helpers.array_element(POST_TEMPLATES)

    media_count = F.number.int(min=0, max=3)
    # A news post must have at least one media item or one link: with no media a
    # link is mandatory; with media a link only shows up occasionally.
    has_links = media_count == 0 or F.datatype.boolean(0.08)

    tier = F.helpers.array_element(["small", "medium", "large", "viral"])
    status = F.helpers.array_element(["published", "published", "published", "published", "draft", "removed"])

    record = {
        "_id": random_hex_id(24),
        "publicId": random_public_id(),
        "type": "news",
        "authorId": author_id,
        "container": container,
        "text": text,
        "attachments": {
            "links": random_links() if has_links else [],
            "media": random_media(media_count) if media_count > 0 else [],
        },
        "stats": stats_for_tier(tier),
        "visibility": {"scope": "global"},
        "status": status,
        "publishedAt": None if status == "draft" else to_iso(base_date),
        "updatedAt": to_iso(base_date),
        "newsData": {
            "tone": tone,
            "pages": random_pages(base_date),
        },
        "opinionData": None,
    }

    reputation = random_reputation(base_date)
    if reputation:
        record["reputation"] = reputation

    return record


posts = [make_post() for _ in range(js_to_length(N))]

# Invariant: every news post has at least one media item or one link.
for p in posts:
    if p["type"] == "news" and len(p["attachments"]["media"]) == 0 and len(p["attachments"]["links"]) == 0:
        raise RuntimeError(f"Post {p['_id']} has neither media nor links")

media_info = media.flush()

write_stdout(dumps(posts))
write_stderr(
    f"\n{len(posts)} posts generated. {media_info['added']} media docs added "
    f"-> {media_info['file']} ({media_info['total']} total)\n"
)
