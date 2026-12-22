import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATORS = REPO_ROOT / "scripts" / "data_generators"


def _write_json(path: Path, value: object) -> str:
    path.write_text(json.dumps(value), encoding="utf-8")
    return str(path)


def _run(script: str, args: list[str], cwd: Path) -> list[dict]:
    result = subprocess.run(
        [sys.executable, str(GENERATORS / script), *args],
        cwd=cwd,
        env={**os.environ, "SEED": "314159"},
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"{script} failed:\n{result.stderr.decode('utf-8', 'replace')}")
    return json.loads(result.stdout)


def test_comment_replies_are_flattened_and_mention_answered_author(tmp_path: Path) -> None:
    users = [
        {"_id": f"user-{index}", "handle": f"handle{index}"}
        for index in range(8)
    ]
    posts = [{"_id": "post-1", "status": "published"}]
    users_path = _write_json(tmp_path / "users.json", users)
    posts_path = _write_json(tmp_path / "posts.json", posts)

    comments = _run("generate_comments.py", ["120", posts_path, users_path], tmp_path)
    users_by_handle = {user["handle"]: user["_id"] for user in users}
    comments_by_id = {comment["_id"]: comment for comment in comments}
    roots = {comment["_id"] for comment in comments if comment["parentComment"] is None}
    mentions = []

    for index, comment in enumerate(comments):
        parent_id = comment["parentComment"]
        if parent_id is None:
            continue
        assert parent_id in roots
        if comment["text"].startswith("@"):
            mention = comment["text"].split(maxsplit=1)[0][1:]
            mentions.append(comment)
            assert index > 0
            previous = comments[index - 1]
            assert previous["parentComment"] == parent_id
            assert users_by_handle[mention] == previous["authorId"]
            assert comments_by_id[parent_id]["postId"] == comment["postId"]

    assert mentions


def test_reply_notifications_target_mentioned_thread_author(tmp_path: Path) -> None:
    users = [
        {"_id": "root-author", "handle": "root"},
        {"_id": "reply-author", "handle": "reply"},
        {"_id": "answer-author", "handle": "answer"},
        {"_id": "outsider", "handle": "outsider"},
    ]
    posts = [{"_id": "post-1", "status": "published", "authorId": "root-author"}]
    comments = [
        {
            "_id": "root-comment",
            "parentComment": None,
            "postId": "post-1",
            "authorId": "root-author",
            "text": "Root",
            "createdAt": "2024-01-01T00:00:00.000Z",
        },
        {
            "_id": "first-reply",
            "parentComment": "root-comment",
            "postId": "post-1",
            "authorId": "reply-author",
            "text": "First reply",
            "createdAt": "2024-01-01T00:01:00.000Z",
        },
        {
            "_id": "mentioned-reply",
            "parentComment": "root-comment",
            "postId": "post-1",
            "authorId": "answer-author",
            "text": "@reply I am answering you",
            "createdAt": "2024-01-01T00:02:00.000Z",
        },
        {
            "_id": "unrelated-mention",
            "parentComment": "root-comment",
            "postId": "post-1",
            "authorId": "answer-author",
            "text": "@outsider unrelated",
            "createdAt": "2024-01-01T00:03:00.000Z",
        },
    ]
    args = [
        "20",
        _write_json(tmp_path / "posts.json", posts),
        _write_json(tmp_path / "users.json", users),
        _write_json(tmp_path / "comments.json", comments),
    ]
    args.extend(
        _write_json(tmp_path / f"{name}.json", [])
        for name in ("memberships", "follows", "user-lists", "list-posts", "saved-lists")
    )

    notifications = _run("generate_notifications.py", args, tmp_path)
    replies = {
        notification["source"]["replyId"]: notification
        for notification in notifications
        if notification["type"] == "replies"
    }

    assert replies["first-reply"]["recipientId"] == "root-author"
    assert replies["mentioned-reply"]["recipientId"] == "reply-author"
    assert replies["unrelated-mention"]["recipientId"] == "root-author"
    assert all(notification["source"]["commentId"] == "root-comment" for notification in replies.values())
