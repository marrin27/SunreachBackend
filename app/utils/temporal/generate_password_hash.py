"""
Development utility to generate password hashes compatible with the backend
login system (app/core/security.py -> PasswordHash.recommended(), Argon2id).

This extends the original single-password script with three extra modes,
aimed specifically at working with generated/seed JSON data:

  1. Single password (original behavior, unchanged):
       python generate_password_hash.py "DevPassword123!"
       python generate_password_hash.py "DevPassword123!" --verify "$argon2id$..."

  2. Batch mode — hash a list of passwords (positional args, or one per line
     from --file) and print a JSON array of {"password": ..., "hash": ...}:
       python generate_password_hash.py --batch "pass1" "pass2" "pass3"
       python generate_password_hash.py --batch --file passwords.txt > hashes.json

  3. Patch-seed mode — the one that actually solves "I don't know any of my
     generated users' passwords". Reads a JSON array of user records (like
     users.json), hashes ONE dev password (shared by default, so every
     seeded account logs in with the same known credential), writes a
     patched copy with real `passwordHash` values, and emits a companion
     credentials file listing email + plaintext password for reference.

       python generate_password_hash.py "DevPassword123!" \
           --patch-seed users.json \
           --output users.hashed.json \
           --credentials-output credentials.json

     Use --per-user to instead hash a DIFFERENT random password per user
     (more realistic, but then nobody can log in without looking up the
     credentials file — shared mode is usually what you want for QA).

Do not commit real production passwords.
Do not store plain text passwords in JSON seed files (the credentials file
this script writes is for local/dev use only — treat it like a secret).
"""

from __future__ import annotations

import argparse
import getpass
import json
import secrets
import string
import sys
from pathlib import Path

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


def random_dev_password() -> str:
    # Readable-ish but decently random, for --per-user mode.
    alphabet = string.ascii_letters + string.digits
    return "Dev-" + "".join(secrets.choice(alphabet) for _ in range(10)) + "!"


def run_batch(passwords: list[str]) -> int:
    results = [{"password": p, "hash": generate_hash(p)} for p in passwords]
    print(json.dumps(results, indent=2))
    return 0


def run_patch_seed(
    input_path: Path,
    output_path: Path,
    credentials_output_path: Path,
    shared_password: str | None,
    per_user: bool,
    email_field: str,
    hash_field: str,
) -> int:
    users = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(users, list):
        raise ValueError("Input file must contain a JSON array of user records.")

    shared_hash = generate_hash(shared_password) if (shared_password and not per_user) else None

    credentials = []
    for user in users:
        if per_user:
            plain = random_dev_password()
            hashed = generate_hash(plain)
        else:
            plain = shared_password
            hashed = shared_hash

        user[hash_field] = hashed
        credentials.append(
            {
                "email": user.get(email_field, user.get("handle", user.get("_id"))),
                "password": plain,
            }
        )

    output_path.write_text(json.dumps(users, indent=2), encoding="utf-8")
    credentials_output_path.write_text(json.dumps(credentials, indent=2), encoding="utf-8")

    print(f"Patched {len(users)} user(s).")
    print(f"Updated data written to: {output_path}")
    print(f"Credentials written to: {credentials_output_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Argon2 password hashes compatible with the backend login system."
    )

    parser.add_argument(
        "password",
        nargs="?",
        help="Plain text password to hash (single mode). If omitted, it will be requested securely.",
    )
    parser.add_argument(
        "--verify",
        metavar="HASH",
        help="Verify the provided password against an existing hash instead of generating a new one.",
    )

    parser.add_argument(
        "--batch",
        action="store_true",
        help="Batch mode: hash multiple passwords at once and print a JSON array.",
    )
    parser.add_argument(
        "passwords",
        nargs="*",
        help="Passwords for --batch mode (ignored otherwise).",
    )
    parser.add_argument(
        "--file",
        metavar="PATH",
        help="With --batch: read one password per line from this file instead of argv.",
    )

    parser.add_argument(
        "--patch-seed",
        metavar="USERS_JSON",
        help="Patch-seed mode: path to a JSON array of user records to hash passwords for.",
    )
    parser.add_argument(
        "--output",
        metavar="PATH",
        help="With --patch-seed: where to write the patched JSON (default: <input>.hashed.json).",
    )
    parser.add_argument(
        "--credentials-output",
        metavar="PATH",
        help="With --patch-seed: where to write the plaintext credentials list (default: credentials.json).",
    )
    parser.add_argument(
        "--per-user",
        action="store_true",
        help="With --patch-seed: generate a different random password per user instead of one shared password.",
    )
    parser.add_argument(
        "--email-field",
        default="email",
        help="With --patch-seed: field name to use as the identifier in the credentials file (default: email).",
    )
    parser.add_argument(
        "--hash-field",
        default="passwordHash",
        help="With --patch-seed: field name to overwrite with the new hash (default: passwordHash).",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.patch_seed:
            input_path = Path(args.patch_seed)
            output_path = Path(args.output) if args.output else input_path.with_suffix(".hashed.json")
            credentials_output_path = (
                Path(args.credentials_output) if args.credentials_output else Path("credentials.json")
            )
            shared_password = args.password if not args.per_user else None
            if not args.per_user and not shared_password:
                shared_password = read_password_from_prompt()
            return run_patch_seed(
                input_path,
                output_path,
                credentials_output_path,
                shared_password,
                args.per_user,
                args.email_field,
                args.hash_field,
            )

        if args.batch:
            if args.file:
                passwords = [
                    line.strip() for line in Path(args.file).read_text(encoding="utf-8").splitlines() if line.strip()
                ]
            else:
                passwords = args.passwords
            if not passwords:
                raise ValueError("No passwords provided for --batch mode.")
            return run_batch(passwords)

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
