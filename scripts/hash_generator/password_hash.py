"""password_hash.py - Argon2id hashing helper for the data generators.

Shared Argon2id hashing helper, compatible with the backend's
PasswordHash.recommended() (pwdlib / argon2-cffi in Python).

COMPATIBILITY NOTE: pwdlib/argon2-cffi parse the PHC parameter string strictly
as `m=...,t=...,p=...`, while node-argon2 (used by the earlier Node generators)
wrote `m=...,p=...,t=...`. argon2-cffi already emits `m,t,p`, so
reorder_argon2_params() is a no-op safety net that still repairs hashes coming
from a node-argon2 producer.
"""
import re

from argon2 import PasswordHasher, Type

# Same parameters as the backend's PasswordHash.recommended() default.
# (Option names follow the node-argon2 spelling for compatibility with older callers.)
DEFAULT_OPTIONS = {
    'type': Type.ID,
    'memoryCost': 65536,  # KiB (64 MB) - matches m=65536
    'timeCost': 3,  # matches t=3
    'parallelism': 4,  # matches p=4
}


def reorder_argon2_params(hash_):
    return re.sub(r'\$m=(\d+),p=(\d+),t=(\d+)\$', r'$m=\1,t=\3,p=\2$', hash_, count=1)


def hash_password(plain_password, options=None):
    opts = {**DEFAULT_OPTIONS, **(options or {})}
    hasher = PasswordHasher(
        time_cost=opts['timeCost'],
        memory_cost=opts['memoryCost'],
        parallelism=opts['parallelism'],
        type=opts['type'],
    )
    return reorder_argon2_params(hasher.hash(plain_password))


def verify_password(plain_password, hashed_password):
    try:
        # The hasher reads the params straight from the hash string itself.
        return PasswordHasher().verify(hashed_password, plain_password)
    except Exception:  # VerificationError, InvalidHashError, ...: any failure means "does not match"
        return False
