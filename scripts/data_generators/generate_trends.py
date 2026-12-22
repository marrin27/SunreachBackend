"""generate_trends.py - the Explore "trends" records (spotlights and topic cards per tab).

Rules:
- "voices" are 3 REAL users (handles from users.json), drawn among the 24 active
  users with most followers; never invented.
- "media" is the URL of an image of the fixed media pool, never an external URL.
- Exactly one item per tab may carry "activityLabel" instead of mentionsCount/mentionsUnit.

Usage (run it AFTER generate_users):
  python generate_trends.py [usersJsonPath] > trends.json
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import functools

from jsfaker import F
from json_io import dumps, read_collection
from jsutil import arg, setup_io, write_stdout
from media_registry import create_media_registry

setup_io()

USERS_PATH = arg(0, "users.json")
media = create_media_registry()

PROMINENT_USER_COUNT = 24


def _followers(u):
    stats = u.get("stats")
    value = stats.get("followers") if isinstance(stats, dict) else None
    return 0 if value is None else value


_active = [
    u
    for u in read_collection(USERS_PATH)
    if u.get("isActive") is not False and isinstance(u.get("handle"), str) and u.get("handle")
]
_active.sort(key=functools.cmp_to_key(lambda a, b: _followers(b) - _followers(a)))
prominent_handles = [u["handle"] for u in _active[:PROMINENT_USER_COUNT]]

if len(prominent_handles) < 3:
    raise RuntimeError(f'Need at least 3 active users with a handle in "{USERS_PATH}" to build trend voices.')


def random_voices():
    return F.helpers.array_elements(prominent_handles, 3)


# [topic, description, hasMedia, mediaAlt] per tab. The first entry of each tab's
# array becomes that tab's "-spotlight" (order-leading) item.
TAB_CONTENT = {
    "for-you": [
        [
            "Personalized morning digest",
            (
                "Covers the markets open, today\u2019s institutional agenda and the "
                "weather forecast for your configured city."
            ),
            True,
            "Journalist checking headlines on a tablet next to printed financial charts.",
        ],
        [
            "Priority mobility alerts",
            (
                "Transit and municipal services report closures on the main ring "
                "road, the north highway and station access."
            ),
            None,
            None,
        ],
        [
            "Housing tracker",
            (
                "The housing ministry details the rental-assistance calendar for "
                "under-35s and the expanded youth voucher."
            ),
            None,
            None,
        ],
        [
            "Mobile journalism courses",
            (
                "The local public university opens enrollment for digital "
                "verification and multimedia production workshops."
            ),
            None,
            None,
        ],
        [
            "Saved energy coverage",
            (
                "Two research groups publish analysis on self-consumption and "
                "smart grids."
            ),
            None,
            None,
        ],
        [
            "Personalized financial panel",
            "The central bank and market regulator release updated forecasts on inflation and interest rates.",
            None,
            None,
        ],
    ],
    "international": [
        [
            "Council approves energy relief plan",
            "Heads of state agree on joint gas purchases and an extension to industrial price caps.",
            True,
            "European leaders talking in a conference room with EU flags.",
        ],
        [
            "G20 nears digital tax agreement",
            "Finance ministers are drafting a common framework for taxing major tech platforms.",
            None,
            None,
        ],
        [
            "Municipal elections in the capital",
            "The electoral commission confirms record turnout and details the vote-count schedule.",
            True,
            "Voting booths set up in a sports hall.",
        ],
        [
            "Dual-degree program expands",
            "The education ministry adds scholarships for bilingual schools in peri-urban neighborhoods.",
            None,
            None,
        ],
        [
            "City expands refugee shelter network",
            "Local authorities and the refugee agency open 1,200 temporary spots for displaced families.",
            True,
            "Aid workers handing out paperwork to families at a reception center.",
        ],
        [
            "Rapid bus corridors expand downtown",
            "Transit authority announces a tender for 35 km of dedicated lanes and smart stations.",
            True,
            "Passengers boarding an articulated bus at a modern stop.",
        ],
    ],
    "national": [
        [
            "Emergency crews coordinate river flooding",
            "Regional authorities deploy 400 responders and monitoring drones to track the overflow.",
            True,
            "Emergency staff reviewing weather maps at a forward command post.",
        ],
        [
            "National youth housing plan",
            "The cabinet approves major funding to back mortgages and expand the youth rental voucher.",
            None,
            None,
        ],
        [
            "Atlantic storm system",
            "The weather service keeps an orange alert in place for the northwest coast, with gusts above 120 km/h.",
            None,
            None,
        ],
        [
            "Four-day workweek pilot",
            "Labor authorities publish preliminary results from the companies enrolled and the impact on productivity.",
            True,
            "Office team reviewing reports around a shared desk.",
        ],
        [
            "Mobile health clinics expand",
            "Regional health services add two mobile units for cancer screenings in rural areas.",
            True,
            "Medical staff checking equipment inside a mobile health unit.",
        ],
        [
            "Downtown congestion charge proposal",
            "City hall opens public comment on a low-emissions zone for the historic center.",
            None,
            None,
        ],
    ],
    "society": [
        [
            "National long-term care plan",
            "Social services announce staffing increases and a new tracking platform for dependents.",
            True,
            "Care worker accompanying an elderly resident at a day center.",
        ],
        [
            "Schools extend playground hours",
            "Education signs agreements with municipalities to guarantee safe spaces after class.",
            None,
            None,
        ],
        [
            "Mobile food markets roll out",
            "Agriculture ministry backs traveling markets with locally sourced goods in provincial capitals.",
            None,
            None,
        ],
        [
            "Regional bookmobiles launch routes",
            "Local governments unveil bookmobile routes carrying more than 50,000 titles.",
            True,
            "Librarians organizing books at an outdoor book fair.",
        ],
        [
            "Mental health moves to primary care",
            "Health authorities launch a campaign to strengthen psychological support at general clinics.",
            None,
            None,
        ],
    ],
    "culture": [
        [
            "Theater revives former factory space",
            "A leading performing-arts institute opens a permanent stage inside a restored industrial building.",
            True,
            "A cast bowing to the audience inside a converted industrial hall.",
        ],
        [
            "Independent film festival lineup",
            "The festival announces its official selection with 60 international premieres.",
            None,
            None,
        ],
        [
            "Virtual book club launches",
            "The public library network schedules monthly sessions on Latin American fiction.",
            True,
            "People on a video call together while reading at home.",
        ],
        [
            "Outdoor music series returns",
            "The city books acoustic sets on landmark rooftop terraces through the season.",
            None,
            None,
        ],
        [
            "New memorial murals unveiled",
            "The city adds ten pieces to its street-art route honoring historic journalists.",
            None,
            None,
        ],
        [
            "Neighborhood audiovisual archive",
            "A local archive digitizes resident interviews and folds them into the municipal collection.",
            True,
            "Archivists reviewing photographic material in an archive room.",
        ],
    ],
    "sports": [
        [
            "Women\u2019s futsal league final",
            "The federation streams the final in full HD with live stats and commentary.",
            True,
            "A women\u2019s team celebrating a goal in front of their fans.",
        ],
        [
            "Metropolitan league final",
            "The home club claims the title with a 3-2 win in a closely fought final.",
            None,
            None,
        ],
        [
            "Charity cycling route",
            "More than 2,000 riders complete the mountain route to raise funds for pediatric cancer research.",
            True,
            "A pack of cyclists riding along a mountain road.",
        ],
        [
            "Youth academy promotion",
            "The women\u2019s youth squad moves up a division after an unbeaten season.",
            True,
            "Young players gathered around their coach.",
        ],
        [
            "Gym scheduling expands",
            "The regional authority extends evening access for school clubs and municipal leagues.",
            None,
            None,
        ],
        [
            "Fantasy league goes collaborative",
            "League users are sharing crowd-sourced stats and matchday projections.",
            None,
            None,
        ],
    ],
}

results = []
order = 1

for tab_id, items in TAB_CONTENT.items():
    for idx, item in enumerate(items):
        topic, description, has_media, media_alt = item
        is_spotlight = idx == 0
        # Roughly a fifth of items trade mention counts for a live-activity label.
        use_activity_label = F.datatype.boolean(0.5) if is_spotlight else F.datatype.boolean(0.12)

        results.append(
            {
                "_id": f"{tab_id}-spotlight" if is_spotlight else f"{tab_id}-{idx}",
                "tabId": tab_id,
                "order": order,
                "topic": topic,
                "description": description,
                "media": media.image()["url"] if has_media else None,
                "mediaAlt": media_alt if has_media else None,
                "mentionsCount": None if use_activity_label else F.number.int(min=3500, max=27000),
                "mentionsUnit": None
                if use_activity_label
                else F.helpers.array_element(["mentions", "mentions", "mentions", "updates"]),
                "activityLabel": F.helpers.array_element(
                    ["Live coverage", "Minute-by-minute coverage", "National coverage"]
                )
                if use_activity_label
                else None,
                "voices": random_voices(),
            }
        )
        order += 1

write_stdout(dumps(results) + "\n")
