"""generate_user_settings.py - plausible per-user settings records
(locale, theme, notificationDelivery, userId). One row per user.

Usage:
  python generate_user_settings.py [usersJsonPath] > user_settings.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from jsfaker import F
from json_io import dumps, read_json
from jsutil import arg, console_error, random_hex_id, setup_io, write_stdout

setup_io()

USERS_PATH = arg(0, 'users.json')

users = read_json(USERS_PATH) or []
if not users:
    console_error('Need at least one user to generate settings.')
    sys.exit(1)

LOCALE_POOL = ['en', 'en', 'en', 'en', 'en-US', 'en-GB', 'es', 'fr', 'de']
THEME_POOL = ['system', 'system', 'light', 'dark']
DELIVERY_POOL = ['in-app', 'in-app', 'email', 'push', 'none']

results = [
    {
        '_id': random_hex_id(24),
        'locale': F.helpers.array_element(LOCALE_POOL),
        'theme': F.helpers.array_element(THEME_POOL),
        'notificationDelivery': F.helpers.array_element(DELIVERY_POOL),
        'userId': u.get('_id'),
    }
    for u in users
]

write_stdout(dumps(results))
