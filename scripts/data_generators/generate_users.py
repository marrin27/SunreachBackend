"""generate_users.py - plausible user/account records for Sunreach.

Usage:
  python generate_users.py [count] [password] > output.json
  python generate_users.py 60 "DevPassword123!" > users.json
  python generate_users.py 60 --per-user > users.json   (credentials are printed on stderr)

passwordHash is a REAL Argon2id hash (see password_hash.py). Every generated
user shares the same dev password by default; pass --per-user for a random one
per account (the credentials list is printed to stderr).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hash_generator"))

import re
import secrets

from jsfaker import F
from json_io import dumps
from jsutil import arg, js_parse_int, js_to_length, random_hex_id, setup_io, write_stderr, write_stdout
from media_registry import create_media_registry
from password_hash import hash_password

setup_io()

# Avatars and covers are documents of the backend `media` collection; the user
# only stores the backend URL. They are always picked from the registry's small
# FIXED pool of images, so many users share the same few files.
media = create_media_registry()

N = js_parse_int(arg(0, '30'), 10)
RAW_PASSWORD_ARG = sys.argv[2] if len(sys.argv) > 2 else None
PER_USER = RAW_PASSWORD_ARG == '--per-user'
SHARED_PASSWORD = None if PER_USER else (RAW_PASSWORD_ARG if RAW_PASSWORD_ARG else 'DevPassword123!')


def random_dev_password():
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    body = ''.join(alphabet[secrets.randbelow(len(alphabet))] for _ in range(10))
    return f'Dev-{body}!'


TOPICS = [
    'Urban mobility', 'Climate alerts', 'Community networks', 'Open data',
    'Accessibility', 'Coastal volunteering', 'Maritime alerts', 'Fact-checking',
    'Global coverage', 'Collaborative networks', 'Street culture', 'Emergency response',
    'Public health', 'Energy', 'Public transit', 'Neighborhood safety',
    'Local journalism', 'Citizen science', 'Housing', 'Wildlife & nature',
]

CITIES_NEIGHBORHOODS = [
    ['London', 'Hackney'], ['New York', 'Brooklyn'], ['Chicago', 'Wicker Park'],
    ['Toronto', 'Kensington Market'], ['Dublin', 'Temple Bar'], ['Sydney', 'Newtown'],
    ['Manchester', 'Northern Quarter'], ['Austin', 'East Side'], ['Seattle', 'Capitol Hill'],
    ['Berlin', 'Kreuzberg'], ['Vancouver', 'Mount Pleasant'], ['Amsterdam', 'De Pijp'],
    ['Melbourne', 'Fitzroy'], ['Boston', 'Jamaica Plain'], ['Denver', 'RiNo'],
]

ACCOUNT_PREFIXES = [
    'Alert', 'Radio', 'Daily', 'Monitor', 'Frontline', 'Network', 'Forum',
    'Climate', 'Hub', 'Data', 'Culture', 'Mobility', 'Relief', 'Community',
    'Watch', 'Live', 'Signal', 'Grid',
]

BIO_POOL = [
    'Neighborhood network coordinating safety, weather and mobility reports across the city.',
    'Collaborative, real-time journalism covering summits, urban alerts and live fact-checks.',
    'Community-run station linking coastal neighborhoods through weather and cultural alerts.',
    'Citizen team cross-referencing transit, bike and pedestrian data to flag incidents early.',
    'Neighborhood collective coordinating block-level alerts and tracking public services.',
    'Independent outlet covering local politics, housing and everyday city life.',
    'Volunteer-run emergency dispatch relaying verified alerts in under ten minutes.',
    'Open-data collective visualizing energy, transit and air-quality trends for the region.',
    'Grassroots climate watch tracking flooding, heatwaves and storm response across boroughs.',
    'Cultural collective spotlighting independent music, art and pop-up events citywide.',
]

HIGHLIGHT_POOL = [
    'Cross-agency alert system integrated with city transit',
    'Volunteer emergency channel with a 6-minute average response',
    'Interactive map of community climate shelters',
    'Citizen reporter network spanning a dozen districts',
    'Weekly open community assemblies',
    'Award-winning accessible transit dashboard',
    'Verified breaking alerts in under 8 minutes',
    'Open-data energy consumption dashboard',
    'Flagship investigative series on housing costs',
    'Live coverage desk for regional emergencies',
]

COVER_ALTS = [
    'Panoramic city skyline under a cloudy sky.',
    'Newsroom with monitors showing live charts and maps.',
    'Community assembly inside a neighborhood center.',
    'Concert stage lit up at dusk in an urban setting.',
    'Radio studio with microphones facing a city-view window.',
    'Flooded street with volunteers directing traffic.',
]


def joined_date():
    months = [
        'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
        'September', 'October', 'November', 'December',
    ]
    year = F.number.int(min=2013, max=2024)
    month = F.helpers.array_element(months)
    return {'month': month, 'year': year}


def make_handle():
    base = F.helpers.array_element(ACCOUNT_PREFIXES) + F.word.noun(min_length=4, max_length=9)
    return re.sub(r'[^a-zA-Z0-9]', '', base)


# Handles must be unique (case-insensitively): login, profile routes and the
# unique index on handleNormalized all depend on it.
USED_HANDLES = set()


def make_unique_handle():
    handle = make_handle()
    attempt = 0
    while handle.lower() in USED_HANDLES and attempt < 50:
        handle = make_handle()
        attempt += 1
    suffix = 2
    while handle.lower() in USED_HANDLES:
        handle = f'{make_handle()}{suffix}'
        suffix += 1
    USED_HANDLES.add(handle.lower())
    return handle


def make_display_name(handle, rich):
    if not rich:
        return handle
    return F.helpers.array_element([
        f'{handle} Network',
        f'{handle} Live',
        f'{handle} Collective',
        f'{handle} Community',
        handle,
    ])


def make_user():
    user_id = random_hex_id(24)
    handle = make_unique_handle()
    handle_normalized = handle.lower()

    # 85% of accounts are "rich" profiles; 15% stay minimal.
    rich = F.datatype.boolean(0.85)

    # Independent variation flags, so rich accounts don't all look the same.
    has_avatar = rich and F.datatype.boolean(0.75)
    has_cover = rich and F.datatype.boolean(0.7)
    has_bio = rich and F.datatype.boolean(0.9)
    has_website = rich and F.datatype.boolean(0.65)
    has_joined = rich and F.datatype.boolean(0.9)
    has_location = rich and F.datatype.boolean(0.85)
    highlights_count = F.number.int(min=0, max=4) if rich else 0
    tags_count = F.number.int(min=0, max=4) if rich else 0
    verified = rich and F.datatype.boolean(0.18)
    is_active = F.datatype.boolean(0.95)

    # Stats range spans from just-getting-started to well-established.
    stats_tier = F.helpers.array_element(['starter', 'growing', 'established', 'major']) if rich else 'none'
    stats_by_tier = {
        'none': {'following': 0, 'followers': 0, 'posts': 0, 'forumMemberships': 0},
        'starter': {
            'following': F.number.int(min=0, max=40),
            'followers': F.number.int(min=0, max=300),
            'posts': F.number.int(min=0, max=50),
            'forumMemberships': F.number.int(min=0, max=5),
        },
        'growing': {
            'following': F.number.int(min=40, max=250),
            'followers': F.number.int(min=300, max=15000),
            'posts': F.number.int(min=50, max=800),
            'forumMemberships': F.number.int(min=2, max=12),
        },
        'established': {
            'following': F.number.int(min=100, max=500),
            'followers': F.number.int(min=15000, max=80000),
            'posts': F.number.int(min=500, max=2500),
            'forumMemberships': F.number.int(min=5, max=18),
        },
        'major': {
            'following': F.number.int(min=200, max=1000),
            'followers': F.number.int(min=80000, max=300000),
            'posts': F.number.int(min=1500, max=6000),
            'forumMemberships': F.number.int(min=8, max=30),
        },
    }

    # Avatar and cover come from the fixed pool; avoid the same image for both.
    avatar = media.image() if has_avatar else None
    cover = media.image(exclude=[avatar['id']] if avatar else []) if has_cover else None

    return {
        '_id': user_id,
        'displayName': make_display_name(handle, rich),
        'handle': f'{handle}',
        'avatarUrl': avatar['url'] if avatar else None,
        'isVerified': verified,
        'coverImage': cover['url'] if cover else None,
        'coverAlt': F.helpers.array_element(COVER_ALTS) if has_cover else '',
        'bio': F.helpers.array_element(BIO_POOL) if has_bio else '',
        'location': (
            [f'{c} \u00b7 {b}' for c, b in CITIES_NEIGHBORHOODS][
                F.number.int(min=0, max=len(CITIES_NEIGHBORHOODS) - 1)]
            if has_location else ''),
        'website': (
            f"{handle_normalized}.{F.helpers.array_element(['org', 'coop', 'media', 'com', 'net', 'io'])}"
            if has_website else None),
        'joined': joined_date() if has_joined else None,
        'stats': stats_by_tier[stats_tier],
        'reputation': F.number.int(min=0, max=120) if rich else 0,
        'highlights': F.helpers.array_elements(HIGHLIGHT_POOL, highlights_count),
        'tags': F.helpers.array_elements(TOPICS, tags_count),
        'handleNormalized': handle_normalized,
        'email': f'{handle_normalized}@news-social.local',
        'emailNormalized': f'{handle_normalized}@news-social.local',
        'passwordHash': None,  # filled in below, after hashing
        'isActive': is_active,
    }


def main():
    users = [make_user() for _ in range(js_to_length(N))]
    # Deletable test media owned by the first two users, to exercise
    # DELETE /media/{id} (owner -> 204, other user -> 403).
    sandbox = media.add_sandbox([u['_id'] for u in users])
    media_info = media.flush()
    write_stderr(f"\n{media_info['added']} media docs added -> {media_info['file']} ({media_info['total']} total)\n")
    for item in sandbox:
        owner = next((u for u in users if u['_id'] == item['ownerId']), None)
        write_stderr(f"Sandbox media owned by {owner['email']}: {', '.join(item['mediaIds'])}\n")

    if PER_USER:
        credentials = []
        for user in users:
            plain = random_dev_password()
            user['passwordHash'] = hash_password(plain)
            credentials.append({'email': user['email'], 'password': plain})
        write_stdout(dumps(users))
        write_stderr(f'\n{len(users)} users generated with per-user random passwords.\n')
        write_stderr(f'Credentials:\n{dumps(credentials)}\n')
    else:
        shared_hash = hash_password(SHARED_PASSWORD)
        for user in users:
            user['passwordHash'] = shared_hash
        write_stdout(dumps(users))
        write_stderr(f'\n{len(users)} users generated. Shared dev password: "{SHARED_PASSWORD}"\n')


main()
