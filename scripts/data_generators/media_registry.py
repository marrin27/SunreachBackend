"""media_registry.py - fixed media pool shared by the data generators.

Shared helper for the Sunreach data generators. Every image/video comes from
here as a document of the backend `media` collection, with EXACTLY the fields
MediaService.upload_file() stores:

    id, object_key, original_filename, content_type, size_bytes, sha256,
    status, created_at   (+ created_by)

There is no `_id` and NO `url` in the stored docs; the URL is returned by
image()/video() for convenience (posts/users embed it), built like
LocalMediaStorage.get_url():  {PUBLIC_BASE_URL}{LOCAL_MEDIA_ROUTE}/{object_key}

FIXED POOL: 7 images + 3 videos with deterministic ids / object keys, so every
run produces the SAME documents and URLs:

    images/seed/seed-image-1.png ... seed-image-7.png
    videos/seed/seed-video-1.mp4 ... seed-video-3.mp4

SANDBOX (add_sandbox): a few deletable media owned by the first two users.

Environment variables (all optional): PUBLIC_BASE_URL, LOCAL_MEDIA_ROUTE,
MEDIA_JSON, MEDIA_EXTENDED_JSON, MEDIA_FILES_DIR (see the module docs).
"""
import hashlib
import os
import random
import struct
import sys
import zlib
from urllib.parse import quote

import json_io
from jsutil import date_parse, js_truthy, to_iso, write_stderr

PUBLIC_BASE_URL = (os.environ.get('PUBLIC_BASE_URL') or 'http://localhost:8000').rstrip('/')
MEDIA_ROUTE = '/' + (os.environ.get('LOCAL_MEDIA_ROUTE') or '/simulated-media').strip('/')
MEDIA_JSON = os.environ.get('MEDIA_JSON') or 'media.json'
# Default: <backend repo>/.dev-media (same default as LOCAL_MEDIA_DIR in app/core/config.py),
# resolved from this file so it does not depend on the current working directory.
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MEDIA_FILES_DIR = os.environ.get('MEDIA_FILES_DIR') or os.path.join(_REPO_ROOT, '.dev-media')
EXTENDED_JSON = os.environ.get('MEDIA_EXTENDED_JSON') == '1'


def date_value(ms):
    return {'$date': to_iso(ms)} if EXTENDED_JSON else to_iso(ms)


# ---- fixed pool definition --------------------------------------------------
SEED_DIR = 'seed'
SEED_CREATED_AT = date_parse('2024-08-01T00:00:00.000Z')

# One solid color per image so they are visually distinguishable.
IMAGE_COLORS = [
    (200, 70, 70),
    (70, 130, 200),
    (80, 170, 110),
    (220, 170, 60),
    (140, 90, 190),
    (60, 170, 180),
    (120, 120, 120),
]
VIDEO_COUNT = 3


def _pick(arr):
    return arr[int(random.random() * len(arr))]


# ---- minimal PNG encoder (solid color) --------------------------------------
def _png_chunk(type_, data):
    # PNG frames every chunk with its payload length and a CRC over type+data.
    body = type_.encode('ascii') + data
    return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xFFFFFFFF)


def solid_png(width, height, color):
    r, g, b = color
    row = bytes([0]) + bytes([r, g, b]) * width  # filter byte 0 + RGB pixels
    raw = row * height
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)  # 8-bit, RGB
    return (
        bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
        + _png_chunk('IHDR', ihdr)
        + _png_chunk('IDAT', zlib.compress(raw))
        + _png_chunk('IEND', b'')
    )


# ---- pool -------------------------------------------------------------------
def seed_id(name):
    """Deterministic 32-hex id (same shape as uuid4().hex), stable across runs."""
    return hashlib.sha256(f'sunreach-seed:{name}'.encode('utf-8')).hexdigest()[:32]


def dest_of(object_key):
    return os.path.abspath(os.path.join(os.getcwd(), MEDIA_FILES_DIR, object_key))


SANDBOX_DIR = 'sandbox'
SANDBOX_COLORS = [(230, 120, 40), (40, 90, 150), (150, 60, 110), (90, 140, 60)]


def _finish_doc(doc, status, created_by):
    """Adds owner / soft-delete fields shared by every doc builder."""
    if js_truthy(created_by):
        doc['created_by'] = str(created_by)
    if status == 'deleted':
        # Same shape as MediaRepository.mark_deleted()
        doc['deleted_at'] = date_value(SEED_CREATED_AT + 24 * 3600 * 1000)
    return doc


def make_image(dir, name, id_key, color, status='ready', created_by=None):
    data = solid_png(640, 360, color)
    doc = _finish_doc(
        {
            'id': seed_id(id_key),
            'object_key': f'images/{dir}/{name}.png',
            'original_filename': f'{name}.png',
            'content_type': 'image/png',
            'size_bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(),
            'status': status,
            'created_at': date_value(SEED_CREATED_AT),
        },
        status,
        created_by,
    )
    # A deleted media has no object in storage, so no file is written for it.
    return {'doc': doc, 'bytes': data if status == 'ready' else None}


def make_video(dir, name, id_key, n, created_by=None):
    id_ = seed_id(id_key)
    object_key = f'videos/{dir}/{name}.mp4'
    size_bytes = 5_000_000 + n * 1_000_000  # fixed placeholder
    sha256 = hashlib.sha256(id_.encode('utf-8')).hexdigest()
    # Use the real file stats when the video has been dropped into the media dir.
    if MEDIA_FILES_DIR and os.path.exists(dest_of(object_key)):
        with open(dest_of(object_key), 'rb') as fh:
            data = fh.read()
        size_bytes = len(data)
        sha256 = hashlib.sha256(data).hexdigest()
    doc = _finish_doc(
        {
            'id': id_,
            'object_key': object_key,
            'original_filename': f'{name}.mp4',
            'content_type': 'video/mp4',
            'size_bytes': size_bytes,
            'sha256': sha256,
            'status': 'ready',
            'created_at': date_value(SEED_CREATED_AT),
        },
        'ready',
        created_by,
    )
    return {'doc': doc}


IMAGES = [
    make_image(SEED_DIR, f'seed-image-{i + 1}', f'image-{i + 1}', color)
    for i, color in enumerate(IMAGE_COLORS)
]
VIDEOS = [
    make_video(SEED_DIR, f'seed-video-{i + 1}', f'video-{i + 1}', i + 1)
    for i in range(VIDEO_COUNT)
]


def url_of(doc):
    """Same as LocalMediaStorage.get_url(); only for embedding in posts/users."""
    encoded = '/'.join(quote(part, safe="-_.!~*'()") for part in doc['object_key'].split('/'))
    return f'{PUBLIC_BASE_URL}{MEDIA_ROUTE}/{encoded}'


def _pick_from(pool, exclude=None):
    """Random member of `pool`, avoiding the ids in `exclude` when possible."""
    skip = set(exclude or [])
    docs = [p['doc'] for p in pool]
    candidates = [d for d in docs if d['id'] not in skip]
    doc = _pick(candidates if candidates else docs)
    return {**doc, 'url': url_of(doc)}


# ---- registry ---------------------------------------------------------------
class MediaRegistry:
    def __init__(self):
        self._sandbox = []  # deletable test media, filled by add_sandbox()
        self.docs = [p['doc'] for p in [*IMAGES, *VIDEOS]]

    def pool(self):
        """The 10 fixed pool entries WITH their url (used by migrate-media)."""
        return [{**p['doc'], 'url': url_of(p['doc'])} for p in [*IMAGES, *VIDEOS]]

    def image(self, exclude=None):
        return _pick_from(IMAGES, exclude)

    def video(self, exclude=None):
        return _pick_from(VIDEOS, exclude)

    def add_sandbox(self, owner_ids=()):
        """Deletable test media (see header). Owners are the first two ids of
        `owner_ids`. Returns, per owner, the media ids they own."""
        self._sandbox.clear()
        summary = []
        for i, owner_id in enumerate(list(owner_ids)[:2]):
            items = []
            for k in (2 * i + 1, 2 * i + 2):
                items.append(make_image(
                    SANDBOX_DIR, f'sandbox-image-{k}', f'sandbox-image-{k}',
                    SANDBOX_COLORS[k - 1], created_by=owner_id))
            items.append(make_video(
                SANDBOX_DIR, f'sandbox-video-{i + 1}', f'sandbox-video-{i + 1}',
                i + 1, created_by=owner_id))
            if i == 0:
                # Already soft-deleted: GET /media/{id} must answer 404.
                items.append(make_image(
                    SANDBOX_DIR, 'sandbox-image-deleted', 'sandbox-image-deleted',
                    (100, 100, 100), status='deleted', created_by=owner_id))
            self._sandbox.extend(items)
            summary.append({'ownerId': str(owner_id), 'mediaIds': [p['doc']['id'] for p in items]})
        return summary

    def flush(self):
        """Merge the whole fixed pool (+ sandbox) into MEDIA_JSON (by id) and, if
        MEDIA_FILES_DIR is set, write the placeholder PNGs."""
        target = os.path.abspath(os.path.join(os.getcwd(), MEDIA_JSON))
        existing = []
        try:
            existing = json_io.read_json(target) if os.path.exists(target) else []
        except Exception:
            pass  # first run or unreadable file: start fresh
        by_id = {}
        # Replace known pool entries but preserve other media documents in the file.
        for d in existing:
            by_id[d.get('id') if isinstance(d, dict) else None] = d
        all_ = [*IMAGES, *VIDEOS, *self._sandbox]
        docs = [p['doc'] for p in all_]
        for d in docs:
            by_id[d['id']] = d
        json_io.write_text(target, json_io.dumps(list(by_id.values())))

        if MEDIA_FILES_DIR:
            for p in all_:
                if not p.get('bytes'):
                    continue  # videos and deleted media have no generated file
                dest = dest_of(p['doc']['object_key'])
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, 'wb') as fh:
                    fh.write(p['bytes'])
            missing = [v['doc']['object_key'] for v in VIDEOS if not os.path.exists(dest_of(v['doc']['object_key']))]
            if missing:
                write_stderr(
                    f'\nMissing video files (add them manually under {MEDIA_FILES_DIR}):\n  '
                    + '\n  '.join(missing) + '\n')
        return {'file': target, 'total': len(by_id), 'added': len(docs)}


def create_media_registry():
    return MediaRegistry()


def media_attachment(doc, alt=''):
    """Shape stored inside posts: keeps the old fields (type, url, alt, _id) so
    the current frontend keeps working, and adds `mediaId`."""
    is_video = doc['content_type'].startswith('video/')
    item = {'type': 'video' if is_video else 'image', 'mediaId': doc['id'], 'url': doc['url']}
    if not is_video:
        item['alt'] = alt
    return item
