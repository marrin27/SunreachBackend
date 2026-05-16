from __future__ import annotations

"""Normalization helpers for user identifiers."""


def normalize_email(email: str) -> str:
    """Normalize an email address for consistent storage and comparison."""
    return email.strip().lower()


def normalize_handle(handle: str) -> str:
    """Normalize a user handle by stripping whitespace and removing a leading @."""
    clean_handle = handle.strip().lower()

    if clean_handle.startswith("@"):
        clean_handle = clean_handle[1:]

    return clean_handle