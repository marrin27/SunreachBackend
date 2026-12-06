"""migrate-media.js - migrates EXISTING seed JSON files to the fixed media pool of
media_registry.py WITHOUT regenerating them: every _id, authorId, container.id,
createdByUserId... is left untouched, so all relations between collections stay valid.

  users*.json   avatarUrl / coverImage (when not null) -> pool image URLs
                (a user's avatar and cover are never the same image).
  forums*.json  bannerUrl (when not null)               -> pool image URL.
  posts*.json   attachments.media (and pages[].attachments.media) -> pool items
                + `mediaId`; link preview images -> pool image; link urls -> the
                .example urls used by generate_posts.py; every news post that had
                neither media nor links gets one or the other.
  any other     every string that is a /simulated-media/ url (and the { type, url }
  file          objects that hold one) -> pool, so comments, lists, notifications...
                can be passed too.

Idempotent: values that already point to the pool are not touched. Also writes
media.json (pool + sandbox media owned by the first two users of the users file)
and, with MEDIA_FILES_DIR, the PNGs.

Usage:
  python migrate_media.py [--dry] file1.json file2.json ...
  python migrate_media.py users.json forums.json posts.json post-comments.json

Files are recognised by name (users*, forums*, posts*; anything else gets the
generic treatment). Each file is rewritten in place after saving a copy as
<file>.bak (kept if it already exists). --dry only reports.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import math
import random
import re
import shutil

from json_io import dumps, read_json, write_text
from jsutil import console_error, console_log, js_truthy, setup_io
from media_registry import create_media_registry, media_attachment

setup_io()

ARGS = sys.argv[1:]
DRY = "--dry" in ARGS
FILES = [a for a in ARGS if not a.startswith("--")]

if not FILES:
    console_error("Usage: python migrate_media.py [--dry] users.json forums.json posts.json [other.json ...]")
    sys.exit(1)

media = create_media_registry()
POOL = media.pool()
POOL_BY_URL = {d["url"]: d for d in POOL}
POOL_BY_ID = {d["id"]: d for d in POOL}
MEDIA_URL_RE = re.compile(r"^https?://.*/simulated-media/(images|videos)/")
VIDEOS_RE = re.compile(r"/videos/")


def rnd(lo, hi):
    return math.floor(random.random() * (hi - lo + 1)) + lo


def chance(p):
    return random.random() < p


def pick(arr):
    return arr[math.floor(random.random() * len(arr))]


def random_hex_id(length):
    return "".join("0123456789abcdef"[math.floor(random.random() * 16)] for _ in range(length))


ALT_POOL = [
    "Crowd gathered outside a city hall.",
    "Map with highlighted neighborhood alerts.",
    "Volunteers coordinating at a community center.",
    "Rain over a busy street.",
]

# Same templates as generate_posts.py.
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

stats = {}


def bump(file, key, n=1):
    stats.setdefault(file, {})
    stats[file][key] = stats[file].get(key, 0) + n


# ---- users / forums ---------------------------------------------------------
def migrate_users(users, file):
    for u in users:
        avatar = (POOL_BY_URL.get(u.get("avatarUrl")) or media.image()) if js_truthy(u.get("avatarUrl")) else None
        if avatar and u.get("avatarUrl") != avatar["url"]:
            u["avatarUrl"] = avatar["url"]
            bump(file, "avatars")
        if js_truthy(u.get("coverImage")):
            cover = POOL_BY_URL.get(u["coverImage"])
            if not cover or (avatar and cover["id"] == avatar["id"]):
                cover = media.image(exclude=[avatar["id"]] if avatar else [])
                u["coverImage"] = cover["url"]
                bump(file, "covers")


def migrate_forums(forums, file):
    for f in forums:
        if js_truthy(f.get("bannerUrl")) and f["bannerUrl"] not in POOL_BY_URL:
            f["bannerUrl"] = media.image()["url"]
            bump(file, "banners")


# ---- posts ------------------------------------------------------------------
def migrate_media_list(lst, file):
    """Rewrites one media list in place; items already in the pool are kept."""
    used = [i.get("mediaId") for i in lst if i.get("mediaId") in POOL_BY_ID]
    for idx, item in enumerate(list(lst)):
        if item.get("mediaId") in POOL_BY_ID and item.get("url") in POOL_BY_URL:
            continue
        is_video = item.get("type") == "video" or bool(
            VIDEOS_RE.search(item.get("url") if js_truthy(item.get("url")) else "")
        )
        doc = media.video(exclude=used) if is_video else media.image(exclude=used)
        used.append(doc["id"])
        # Keep alt (images only) and _id; drop nothing else.
        alt = item.get("alt")
        rebuilt = media_attachment(doc, alt="" if is_video else ("" if alt is None else alt))
        rebuilt["_id"] = item["_id"] if js_truthy(item.get("_id")) else random_hex_id(24)
        lst[idx] = rebuilt
        bump(file, "media items")


def new_media(count):
    items = []
    used = []
    for _ in range(count):
        doc = media.video(exclude=used) if chance(0.15) else media.image(exclude=used)
        used.append(doc["id"])
        item = media_attachment(doc, alt=pick(ALT_POOL) if chance(0.4) else "")
        item["_id"] = random_hex_id(24)
        items.append(item)
    return items


def new_link():
    url, title, site_name, image_alt = pick(LINK_TEMPLATES)
    return {
        "_id": random_hex_id(24),
        "url": url,
        "title": title,
        "image": media.image()["url"],
        "imageAlt": image_alt,
        "siteName": site_name,
    }


def migrate_links(links, file):
    for link in links:
        tpl = next((t for t in LINK_TEMPLATES if t[1] == link.get("title")), None)
        if tpl and link.get("url") != tpl[0]:
            link["url"] = tpl[0]
            link["siteName"] = tpl[2]
            bump(file, "link urls")
        if js_truthy(link.get("image")) and link["image"] not in POOL_BY_URL:
            link["image"] = media.image()["url"]
            bump(file, "link images")


def _or(value, default):
    return value if js_truthy(value) else default


def migrate_posts(posts, file):
    for p in posts:
        p["attachments"] = _or(p.get("attachments"), {})
        p["attachments"]["links"] = _or(p["attachments"].get("links"), [])
        p["attachments"]["media"] = _or(p["attachments"].get("media"), [])

        migrate_media_list(p["attachments"]["media"], file)
        migrate_links(p["attachments"]["links"], file)

        subtype = p.get("newsData") if p.get("type") == "news" else p.get("opinionData")
        for page in _or(subtype.get("pages") if js_truthy(subtype) else subtype, []):
            page["attachments"] = _or(page.get("attachments"), {"links": [], "media": []})
            migrate_media_list(_or(page["attachments"].get("media"), []), file)
            migrate_links(_or(page["attachments"].get("links"), []), file)

        # News posts need at least one media item or one link.
        if p.get("type") == "news" and not p["attachments"]["media"] and not p["attachments"]["links"]:
            count = rnd(0, 3)
            if count == 0:
                p["attachments"]["links"] = [new_link()]
            else:
                p["attachments"]["media"] = new_media(count)
            bump(file, "empty posts -> link" if count == 0 else "empty posts -> media")


# ---- generic safety net (any file, also run after the structured pass) --------
url_memo = {}  # old url -> pool doc, so the same old url maps to the same asset


def pool_for(old_url):
    # Keep one replacement per source URL so repeated references remain linked
    # to the same asset across posts, comments, and other collections.
    if old_url not in url_memo:
        url_memo[old_url] = media.video() if VIDEOS_RE.search(old_url) else media.image()
    return url_memo[old_url]


def _is_old_media_url(v):
    return isinstance(v, str) and bool(MEDIA_URL_RE.search(v)) and v not in POOL_BY_URL


def walk(value, file):
    if isinstance(value, list):
        for i, v in enumerate(value):
            if _is_old_media_url(v):
                value[i] = pool_for(v)["url"]
                bump(file, "other urls")
            else:
                walk(v, file)
    elif isinstance(value, dict):
        # { type: image|video, url } attachments also get their mediaId.
        if _is_old_media_url(value.get("url")):
            doc = pool_for(value["url"])
            value["url"] = doc["url"]
            if value.get("type") in ("image", "video"):
                value["mediaId"] = doc["id"]
            bump(file, "other urls")
        # Iterate a snapshot because this walk can replace values in-place.
        for k, v in list(value.items()):
            if _is_old_media_url(v):
                value[k] = pool_for(v)["url"]
                bump(file, "other urls")
            else:
                walk(v, file)


# ---- run --------------------------------------------------------------------
loaded = [{"file": f, "data": read_json(f), "base": os.path.basename(f).lower()} for f in FILES]

for entry in loaded:
    file, data, base = entry["file"], entry["data"], entry["base"]
    if base.startswith("users"):
        migrate_users(data, file)
    elif base.startswith("forums"):
        migrate_forums(data, file)
    elif base.startswith("posts"):
        migrate_posts(data, file)
    walk(data, file)
    stats.setdefault(file, {})

users_file = next(
    (loaded_file for loaded_file in loaded if loaded_file["base"].startswith("users")),
    None,
)
sandbox = []
if users_file:
    sandbox = media.add_sandbox([u.get("_id") for u in users_file["data"]])

if not DRY:
    for entry in loaded:
        target = os.path.abspath(os.path.join(os.getcwd(), entry["file"]))
        if not os.path.exists(f"{target}.bak"):
            shutil.copyfile(target, f"{target}.bak")
        write_text(target, dumps(entry["data"]))
    info = media.flush()
    console_log(f"media.json: {info['added']} docs written -> {info['file']} ({info['total']} total)")

console_log("\n[dry run: nothing written]" if DRY else "\nMigrated (backups: <file>.bak):")
for file in FILES:
    parts = [f"{k}: {v}" for k, v in stats[file].items()]
    console_log(f"  {file}: {', '.join(parts) if parts else 'nothing to change'}")
for item in sandbox:
    owner = next((u for u in users_file["data"] if u.get("_id") == item["ownerId"]), None)
    console_log(f"Sandbox media owned by {owner['email']}: {', '.join(item['mediaIds'])}")
