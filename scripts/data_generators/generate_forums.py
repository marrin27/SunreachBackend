"""generate_forums.py - plausible forum/community records for Sunreach.

Usage:
  python generate_forums.py [count] [usersJsonPath] > output.json
  python generate_forums.py 25 users.json > forums.json

createdByUserId is pulled from a real users JSON file, so the datasets
reference each other consistently (strict: no invented ids).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hash_generator"))

import re

from jsfaker import F
from json_io import dumps, read_collection
from jsutil import arg, js_parse_int, js_to_length, random_hex_id, setup_io, to_iso, write_stdout
from media_registry import create_media_registry

setup_io()

N = js_parse_int(arg(0, "15"), 10)
USERS_PATH = arg(1, "users.json")


def load_user_ids():
    # Strict: invented ids would not exist in users.json and break every relation.
    return [u.get("_id") for u in read_collection(USERS_PATH) if u.get("_id")]


USER_IDS = load_user_ids()


# Banners come from the registry's small FIXED image pool (same as users and
# posts, see media_registry.py), so every bannerUrl resolves to a file that
# really exists under simulated-media/images/seed/.
media = create_media_registry()


def random_image_url():
    return media.image()["url"]


TAB_POOL = ["for-you", "national", "international", "society", "culture", "sports"]

# [title, description, bannerAlt] triples.
FORUM_TEMPLATES = [
    [
        "Real-time urban alerts",
        (
            "Coordinated network for reporting traffic closures, neighborhood "
            "incidents and essential service outages across every district."
        ),
        "Illuminated traffic control board glowing at night.",
    ],
    [
        "Everyday economy & consumer watch",
        "Shared tracking of prices, responsible consumption and shifting energy tariffs that affect daily life.",
        "Person reviewing economic charts on a tablet.",
    ],
    [
        "Extreme weather & emergencies",
        "Channel for weather alerts, safe routes and damage reports following storms.",
        "Storm clouds gathering over a coastal city.",
    ],
    [
        "Urban mobility & transit",
        "Open discussion tracking transit line changes, service cuts and sustainable mobility plans.",
        "Busy urban intersection with traffic and light signals.",
    ],
    [
        "International affairs",
        "Collaborative coverage of summits, multilateral agreements and developments affecting the region.",
        "Conference room with people seated around a round table.",
    ],
    [
        "Safer neighborhoods",
        "Collaborative map of incidents, safety alerts and neighborhood support routes.",
        "Illuminated city map spread across a work table.",
    ],
    [
        "Local culture & events",
        "Shared calendar of festivals, exhibitions and cultural gatherings with schedule verification.",
        "Stage lit up for a cultural event.",
    ],
    [
        "Community sports",
        "Coverage of local leagues, neighborhood clubs and grassroots sporting events with citizen participation.",
        "Floodlit sports field at dusk.",
    ],
    [
        "Public interest investigations",
        "Space for sharing findings, open documents and collaborative verification processes.",
        "Desk covered in documents and laptops during an investigation.",
    ],
    [
        "Housing & the city",
        "Conversation on rents, public housing and reports on new urban developments.",
        "Residential apartment blocks in an urban neighborhood.",
    ],
    [
        "Public health & wellbeing",
        "Daily digests of campaigns, health alerts and verified community resources.",
        "Healthcare workers walking through a hospital corridor.",
    ],
    [
        "Local innovation",
        "Best practices in civic innovation, technology pilots and citizen labs.",
        "Table with tech prototypes and open laptops.",
    ],
    [
        "Elite sports",
        "Cross-coverage of international competitions, performance analysis and match schedules.",
        "Floodlit stadium during a live competition.",
    ],
    [
        "Education & schools",
        "Parents, teachers and students sharing updates on local schools, funding and policy changes.",
        "Classroom with students working at their desks.",
    ],
    [
        "Small business & local economy",
        "Support network for independent shops and local entrepreneurs sharing resources and foot-traffic reports.",
        "Storefront of a small independent shop on a busy street.",
    ],
    [
        "Wildlife & green spaces",
        "Tracking urban wildlife sightings, park maintenance and community rewilding projects.",
        "Park pathway lined with trees in early morning light.",
    ],
    [
        "Tech & digital rights",
        "Discussion of local tech policy, data privacy and digital access initiatives.",
        "Close-up of a laptop screen displaying code.",
    ],
    [
        "Arts & independent media",
        "Spotlight on independent creators, zines, galleries and grassroots publishing.",
        "Gallery wall lined with framed artwork.",
    ],
]


def rule_set(title):
    lower = title.lower()
    all_rules = [
        f"Post verifiable content related to {lower}.",
        "Use respectful language in opinions and replies.",
        "Avoid duplicates; add new context before posting.",
        "Do not share personal data or sensitive information.",
        "Include sources when stating relevant figures or facts.",
        "Do not use misleading or out-of-context headlines.",
        "Clearly mark a post when it is an update to a previous one.",
        "No spam, self-promotion or unrelated links.",
        "Stay on topic \u2014 off-topic posts may be removed.",
    ]
    # Vary rule-set length (5 to all of them) for coverage.
    count = F.number.int(min=5, max=len(all_rules))
    return all_rules[:count]


def random_banned_profiles():
    # Most forums have none; a minority have 1-3 banned handles.
    if not F.datatype.boolean(0.15):
        return []
    count = F.number.int(min=1, max=3)
    return [f"@{re.sub(r'[^a-zA-Z0-9]', '', F.internet.username())}" for _ in range(count)]


def random_created_at():
    return to_iso(F.date.between(from_="2022-06-01T00:00:00.000Z", to="2026-06-01T00:00:00.000Z"))


def make_forum(used_titles):
    while True:
        template = F.helpers.array_element(FORUM_TEMPLATES)
        if not (template[0] in used_titles and len(used_titles) < len(FORUM_TEMPLATES)):
            break
    used_titles.add(template[0])

    title, description, default_alt = template
    has_banner = F.datatype.boolean(0.85)
    tab_count = F.number.int(min=1, max=3)

    # Forum "size" tiers for realistic, varied member/discussion counts.
    size_tier = F.helpers.array_element(["new", "small", "medium", "large"])
    size_ranges = {
        "new": {"members": [10, 300], "discussions": [0, 15]},
        "small": {"members": [300, 1500], "discussions": [10, 60]},
        "medium": {"members": [1500, 5000], "discussions": [40, 150]},
        "large": {"members": [5000, 20000], "discussions": [100, 500]},
    }
    m_min, m_max = size_ranges[size_tier]["members"]
    d_min, d_max = size_ranges[size_tier]["discussions"]

    return {
        "_id": random_hex_id(24),
        "title": title,
        "description": description,
        "routeSlug": "+".join(title.lower().split(" ")),
        "bannerUrl": random_image_url() if has_banner else None,
        "bannerAlt": default_alt if has_banner else "",
        "createdAt": random_created_at(),
        "memberCount": F.number.int(min=m_min, max=m_max),
        "discussionCount": F.number.int(min=d_min, max=d_max),
        "tabs": F.helpers.array_elements(TAB_POOL, tab_count),
        "rules": rule_set(title),
        "bannedProfiles": random_banned_profiles(),
        "createdByUserId": F.helpers.array_element(USER_IDS),
    }


used_titles = set()
forums = [make_forum(used_titles) for _ in range(js_to_length(N))]
write_stdout(dumps(forums))
