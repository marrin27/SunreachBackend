import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "check_collections_integrity.py"


def _write_json(directory: Path, name: str, value: object) -> None:
    (directory / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")


def _reply_notification(reply_id: str, recipient_id: str, actor_id: str) -> dict:
    return {
        "_id": f"notification-{reply_id}",
        "type": "replies",
        "recipientId": recipient_id,
        "actorId": actor_id,
        "source": {
            "kind": "reply",
            "postId": "post",
            "commentId": "root",
            "replyId": reply_id,
        },
    }


def test_integrity_checker_accepts_thread_mentions_and_rejects_nonparticipants(tmp_path: Path) -> None:
    collections = tmp_path / "collections"
    collections.mkdir()
    users = [
        {"_id": "root-author", "handle": "root"},
        {"_id": "reply-author", "handle": "reply"},
        {"_id": "answer-author", "handle": "answer"},
        {"_id": "outsider", "handle": "outsider"},
    ]
    posts = [
        {
            "_id": "post",
            "authorId": "root-author",
            "status": "published",
            "container": {"type": "user", "id": "root-author"},
        }
    ]
    comments = [
        {"_id": "root", "parentComment": None, "postId": "post", "authorId": "root-author", "text": "Root"},
        {
            "_id": "first-reply",
            "parentComment": "root",
            "postId": "post",
            "authorId": "reply-author",
            "text": "A reply",
        },
        {
            "_id": "mentioned-reply",
            "parentComment": "root",
            "postId": "post",
            "authorId": "answer-author",
            "text": "@reply I am answering you",
        },
        {
            "_id": "unmentioned-reply",
            "parentComment": "root",
            "postId": "post",
            "authorId": "answer-author",
            "text": "Another reply",
        },
    ]
    notifications = [
        _reply_notification("first-reply", "root-author", "reply-author"),
        _reply_notification("mentioned-reply", "reply-author", "answer-author"),
        _reply_notification("unmentioned-reply", "root-author", "answer-author"),
    ]
    for name, value in (
        ("users", users),
        ("posts", posts),
        ("post_comments", comments),
        ("notifications", notifications),
    ):
        _write_json(collections, name, value)

    valid = subprocess.run(
        [sys.executable, str(CHECKER)],
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    assert valid.returncode == 0, valid.stdout.decode("utf-8", "replace")

    notifications[1]["recipientId"] = "outsider"
    _write_json(collections, "notifications", notifications)
    invalid = subprocess.run(
        [sys.executable, str(CHECKER)],
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    output = invalid.stdout.decode("utf-8", "replace")
    assert invalid.returncode == 1
    assert "notifications replies -> root comment and reply of the SAME post" in output
