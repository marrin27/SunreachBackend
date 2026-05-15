from __future__ import annotations


def normalize_email(email: str) -> str:
    return email.strip().lower()


def normalize_handle(handle: str) -> str:
    clean_handle = handle.strip().lower()

    if clean_handle.startswith("@"):
        clean_handle = clean_handle[1:]

    return clean_handle