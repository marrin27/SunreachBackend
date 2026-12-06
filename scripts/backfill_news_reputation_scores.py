#!/usr/bin/env python3
"""Backfill a realistic `reputation` payload onto news documents.

Two modes, since news mock/seed data and the running MongoDB are two
independent things that must be kept in sync manually across the frontend
and backend repos:

  --target mongo (default): patches documents directly in MongoDB via
      MONGO_URI. Fast for local testing, but any data reseeded from a JSON
      source afterwards will WIPE these changes out again.

  --target json --json-path <file>: rewrites a posts.json-shaped file
      in place (a top-level JSON array of post documents, or an object with
      a top-level array under a `--json-key`, see --json-key). Use this to
      bake reputation examples into the seed data itself, so they survive
      being reseeded into MongoDB afterwards.

Writes a `reputation.status` example alongside the score/signals, but the
backend always recomputes status from those inputs at serve time (see
app/services/news_reputation.py) and never trusts the stored value. This
script imports and calls that exact production function for its preview (and
for the JSON output), so threshold logic is never duplicated and cannot drift
out of sync with what the running app actually computes.

By default all eligible news documents are updated. Set `--coverage` below
`1.0` to leave a random portion untouched, preserving examples of the "no score
yet" state for testing.

Usage:
    python scripts/backfill_news_reputation_scores.py --target mongo --dry-run
    python scripts/backfill_news_reputation_scores.py --target mongo --seed 42
    python scripts/backfill_news_reputation_scores.py --target json \
        --json-path ../frontend/docs/mongodb-model/collections/posts.json --dry-run
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings  # noqa: E402
from app.services.news_reputation import (
    CAUTION_MARGIN,
    DISPUTED_MAX,
    FALSE_MAX,
    SCORE_MAX,
    SCORE_MIN,
    resolve_news_reputation_status_safe,
)

CATEGORIES = [
    "false",
    "disputed",
    "verified",
    "developing",
    "disguised-as-opinion",
    "pending",
]


def build_reputation(now: datetime) -> tuple[dict, str]:
    """Build one reputation payload with a uniformly chosen category."""
    category = random.choice(CATEGORIES)

    if category == "pending":
        payload = {
            "score": None,
            "status": "pending",
            "updatedAt": (now - timedelta(hours=random.randint(0, 72))).isoformat(),
        }
        return payload, "pending"

    if category == "disguised-as-opinion":
        score = random.randint(SCORE_MIN, SCORE_MAX)
        payload = {
            "score": score,
            "status": "disguised-as-opinion",
            "updatedAt": (now - timedelta(hours=random.randint(0, 72))).isoformat(),
            "isDisguisedAsOpinion": True,
        }
        return payload, "disguised-as-opinion"

    if category == "false":
        score = random.randint(SCORE_MIN, FALSE_MAX + CAUTION_MARGIN - 1)
        is_prospective = False
    elif category == "disputed":
        score = random.randint(FALSE_MAX + CAUTION_MARGIN, DISPUTED_MAX + CAUTION_MARGIN - 1)
        is_prospective = False
    elif category == "verified":
        score = random.randint(DISPUTED_MAX + CAUTION_MARGIN, SCORE_MAX)
        is_prospective = False
    elif category == "developing":
        score = random.randint(DISPUTED_MAX + CAUTION_MARGIN, SCORE_MAX)
        is_prospective = True
    else:
        raise ValueError(f"Unknown category: {category!r}")

    status = resolve_news_reputation_status_safe(score, is_disguised_as_opinion=False, is_prospective=is_prospective)

    payload = {
        "score": score,
        "status": status,
        "updatedAt": (now - timedelta(hours=random.randint(0, 72))).isoformat(),
    }
    if is_prospective:
        payload["isProspective"] = True

    return payload, status


def describe_flags(payload: dict) -> str:
    flags = []
    if payload.get("isDisguisedAsOpinion"):
        flags.append("disguised-as-opinion")
    if payload.get("isProspective"):
        flags.append("prospective")
    return f" ({', '.join(flags)})" if flags else ""


def format_score(score: int | float | None) -> str:
    """Formats a reputation score for console preview output.

    `score` is legitimately `None` for the "pending" category — no score has
    been computed yet — so this can't assume an int the way an f-string
    `:3d` spec does.
    """
    return f"{score:3d}" if score is not None else "none"


def run_mongo(args: argparse.Namespace) -> None:
    from pymongo import MongoClient

    settings = get_settings()
    client = MongoClient(settings.mongo_uri)
    db = client[settings.mongo_db_name]
    posts = db[settings.mongo_posts_collection]

    news_docs = list(posts.find({"type": "news"}, {"_id": 1}))
    # Shuffle before slicing so partial coverage is not biased by collection order.
    random.shuffle(news_docs)
    cutoff = int(len(news_docs) * args.coverage)
    docs_to_touch = news_docs[:cutoff]

    print(
        f"[mongo] Found {len(news_docs)} news documents. Touching {len(docs_to_touch)} "
        f"({args.coverage:.0%}); leaving {len(news_docs) - len(docs_to_touch)} without a score."
    )

    now = datetime.now(UTC)

    for doc in docs_to_touch:
        payload, preview_status = build_reputation(now)
        print(
            f"  {doc['_id']}: score={format_score(payload['score'])} "
            f"-> status={preview_status!r}{describe_flags(payload)}"
        )

        if not args.dry_run:
            posts.update_one({"_id": doc["_id"]}, {"$set": {"reputation": payload}})

    if args.dry_run:
        print("\n[mongo] Dry run — no documents were modified.")
    else:
        print(f"\n[mongo] Updated {len(docs_to_touch)} documents.")

    client.close()


def run_json(args: argparse.Namespace) -> None:
    if not args.json_path:
        raise SystemExit("--target json requires --json-path <file>")

    json_path = Path(args.json_path)
    if not json_path.exists():
        raise SystemExit(f"File not found: {json_path}")

    raw = json.loads(json_path.read_text(encoding="utf-8"))
    documents = raw[args.json_key] if args.json_key else raw

    if not isinstance(documents, list):
        raise SystemExit(f"Expected a JSON array at the top level (or under --json-key), got {type(documents)}")

    news_indices = [i for i, doc in enumerate(documents) if doc.get("type") == "news"]
    # Shuffle before slicing so partial coverage is not biased by source-file order.
    random.shuffle(news_indices)
    cutoff = int(len(news_indices) * args.coverage)
    indices_to_touch = set(news_indices[:cutoff])

    print(
        f"[json] Found {len(news_indices)} news documents in {json_path.name}. "
        f"Touching {len(indices_to_touch)} ({args.coverage:.0%}); "
        f"leaving {len(news_indices) - len(indices_to_touch)} without a score."
    )

    now = datetime.now(UTC)

    # Apply changes in source order so the rewritten array stays easy to diff.
    for index in sorted(indices_to_touch):
        doc = documents[index]
        payload, preview_status = build_reputation(now)
        doc_id = doc.get("_id", f"index {index}")
        print(
            f"  {doc_id}: score={format_score(payload['score'])} -> status={preview_status!r}{describe_flags(payload)}"
        )
        payload["status"] = preview_status
        doc["reputation"] = payload

    if args.dry_run:
        print(f"\n[json] Dry run — {json_path} was NOT modified.")
    else:
        json_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n[json] Updated {len(indices_to_touch)} documents in {json_path}.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--target", choices=["mongo", "json"], default="mongo", help="Where to write the generated reputation data."
    )
    parser.add_argument(
        "--json-path", default=None, help="Path to a posts.json-shaped file (required when --target json)."
    )
    parser.add_argument(
        "--json-key",
        default=None,
        help="If the JSON file is an object rather than a top-level array, "
        "the key holding the array of post documents.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print planned changes without writing anything.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducible output.")
    parser.add_argument(
        "--coverage",
        type=float,
        default=1.0,
        help="Fraction of news documents to touch (0-1). The rest are left without a score.",
    )
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    if args.target == "mongo":
        run_mongo(args)
    else:
        run_json(args)


if __name__ == "__main__":
    main()
