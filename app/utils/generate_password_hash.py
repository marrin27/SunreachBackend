"""
Development utility to generate password hashes compatible with the backend login system.

This script uses the same hashing strategy expected by app/core/security.py:
    PasswordHash.recommended()

Current default: Argon2id.

Usage examples on Windows PowerShell:

    python scripts/generate_password_hash.py
    python scripts/generate_password_hash.py "DevPassword123!"
    python scripts/generate_password_hash.py "DevPassword123!" --verify "$argon2id$..."

Recommended location:
    scripts/generate_password_hash.py

Do not commit real production passwords.
Do not store plain text passwords in JSON seed files.
"""

from __future__ import annotations

import argparse
import getpass
import sys

from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()


def generate_hash(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(plain_password, hashed_password)
    except Exception:
        return False


def read_password_from_prompt() -> str:
    password = getpass.getpass("Password to hash: ")
    repeated_password = getpass.getpass("Repeat password: ")

    if password != repeated_password:
        raise ValueError("Passwords do not match.")

    if not password:
        raise ValueError("Password cannot be empty.")

    return password


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Argon2 password hashes compatible with the backend login system."
    )

    parser.add_argument(
        "password",
        nargs="?",
        help="Plain text password to hash. If omitted, it will be requested securely.",
    )

    parser.add_argument(
        "--verify",
        metavar="HASH",
        help="Verify the provided password against an existing hash instead of generating a new one.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        plain_password = args.password or read_password_from_prompt()

        if args.verify:
            is_valid = verify_password(plain_password, args.verify)
            print("VALID" if is_valid else "INVALID")
            return 0 if is_valid else 1

        hashed_password = generate_hash(plain_password)
        print(hashed_password)
        return 0

    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
