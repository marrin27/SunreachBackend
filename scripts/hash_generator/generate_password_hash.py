#!/usr/bin/env python3
"""generate_password_hash.py - adds or refreshes Argon2id `passwordHash` values.

Same modes, same output shapes, same Argon2id parameters as the backend's
PasswordHash.recommended() (see password_hash.py).

Usage:

  Single password:
    python generate_password_hash.py "DevPassword123!"
    python generate_password_hash.py "DevPassword123!" --verify '$argon2id$...'
    python generate_password_hash.py            # prompts securely (hidden input)

  Batch mode - hash a list of passwords, print a JSON array:
    python generate_password_hash.py --batch "pass1" "pass2" "pass3"
    python generate_password_hash.py --batch --file passwords.txt > hashes.json

  Patch-seed mode - hash a dev password once (shared by default) and patch every
  record's passwordHash field in a JSON array file:
    python generate_password_hash.py "DevPassword123!" --patch-seed users.json \
      --output users.json

  Use --per-user for a different random password per record. The plain-text
  passwords are then listed on stderr; add --credentials-output FILE to also
  save them (never commit that file). With a shared password no credentials
  file is written, since it would only repeat that one password.

Do not commit real production passwords.
Do not store plain text passwords in JSON seed files
"""

import getpass
import json
import os
import re
import secrets
import sys

from firebase_admin import credentials

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data_generators"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from json_io import dumps, write_text  # noqa: E402
from jsutil import JS_WS, console_error, console_log, setup_io  # noqa: E402
from password_hash import hash_password, verify_password  # noqa: E402


def random_dev_password():
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    body = "".join(alphabet[secrets.randbelow(len(alphabet))] for _ in range(10))
    return f"Dev-{body}!"


def read_password_from_prompt():
    password = getpass.getpass("Password to hash: ")
    repeated = getpass.getpass("Repeat password: ")
    if password != repeated:
        raise RuntimeError("Passwords do not match.")
    if not password:
        raise RuntimeError("Password cannot be empty.")
    return password


def run_batch(passwords):
    results = [{"password": p, "hash": hash_password(p)} for p in passwords]
    console_log(dumps(results))


def run_patch_seed(
    input_path, output_path, credentials_output_path, shared_password, per_user, email_field, hash_field
):
    with open(input_path, encoding="utf-8") as fh:
        records = json.loads(fh.read())
    if not isinstance(records, list):
        raise RuntimeError("Input file must contain a JSON array of records.")

    # Hash once for shared credentials; per-user mode creates a distinct hash per record.
    shared_hash = None if per_user else hash_password(shared_password)
    credentials = []

    for record in records:
        if per_user:
            plain = random_dev_password()
            hashed = hash_password(plain)
        else:
            plain = shared_password
            hashed = shared_hash
        record[hash_field] = hashed
        email = record.get(email_field)
        if email is None:
            email = record.get("handle")
        if email is None:
            email = record.get("_id")
        credentials.append({"email": email, "password": plain})

    write_text(output_path, dumps(records))

    console_log(f"Patched {len(records)} record(s).")
    console_log(f"Updated data written to: {output_path}")
    if credentials_output_path:
        write_text(credentials_output_path, dumps(credentials))
        console_log(f'Credentials written to: {credentials_output_path}')
    elif per_user:
        console_log(f'Credentials:\n{dumps(credentials)}')

def parse_args(argv):
    args = {
        "password": None,
        "verify": None,
        "batch": False,
        "passwords": [],
        "file": None,
        "patchSeed": None,
        "output": None,
        "credentialsOutput": None,
        "perUser": False,
        "emailField": "email",
        "hashField": "passwordHash",
    }

    def take(i):
        return argv[i] if i < len(argv) else None  # argv[++i] is undefined past the end

    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--verify":
            i += 1
            args["verify"] = take(i)
        elif a == "--batch":
            args["batch"] = True
        elif a == "--file":
            i += 1
            args["file"] = take(i)
        elif a == "--patch-seed":
            i += 1
            args["patchSeed"] = take(i)
        elif a == "--output":
            i += 1
            args["output"] = take(i)
        elif a == "--credentials-output":
            i += 1
            args["credentialsOutput"] = take(i)
        elif a == "--per-user":
            args["perUser"] = True
        elif a == "--email-field":
            i += 1
            args["emailField"] = take(i)
        elif a == "--hash-field":
            i += 1
            args["hashField"] = take(i)
        else:
            rest.append(a)
        i += 1

    if args["batch"]:
        args["passwords"] = rest
    elif rest:
        args["password"] = rest[0]
    return args


def main():
    args = parse_args(sys.argv[1:])

    try:
        if args["patchSeed"]:
            input_path = os.path.abspath(args["patchSeed"])
            output_path = (
                os.path.abspath(args["output"])
                if args["output"]
                else re.sub(r"\.json$", ".hashed.json", input_path, count=1)
            )
            credentials_output_path = (
                os.path.abspath(args["credentialsOutput"])
                if args["credentialsOutput"]
                else None
            )

            shared_password = None if args["perUser"] else args["password"]
            if not args["perUser"] and not shared_password:
                shared_password = read_password_from_prompt()

            run_patch_seed(
                input_path,
                output_path,
                credentials_output_path,
                shared_password,
                args["perUser"],
                args["emailField"],
                args["hashField"],
            )
            return 0

        if args["batch"]:
            passwords = args["passwords"]
            if args["file"]:
                with open(os.path.abspath(args["file"]), encoding="utf-8") as fh:
                    passwords = [line for line in (line.strip(JS_WS) for line in fh.read().split("\n")) if line]
            if not passwords:
                raise RuntimeError("No passwords provided for --batch mode.")
            run_batch(passwords)
            return 0

        plain_password = args["password"] or read_password_from_prompt()

        if args["verify"]:
            is_valid = verify_password(plain_password, args["verify"])
            console_log("VALID" if is_valid else "INVALID")
            return 0 if is_valid else 1

        console_log(hash_password(plain_password))
        return 0
    except Exception as err:  # noqa: BLE001 - report any failure and exit non-zero
        console_error(f"Error: {err}")
        return 1


if __name__ == "__main__":
    setup_io()
    sys.exit(main())
