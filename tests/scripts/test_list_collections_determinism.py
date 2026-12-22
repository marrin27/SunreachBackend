"""The list generators (user_lists, list_posts, saved_lists) must be deterministic.

The test builds its own small dataset in a temporary directory (users, forums,
memberships and posts), so it does not depend on the committed ``collections/``
folder. It then runs each list generator twice and expects byte-identical output.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATORS = REPO_ROOT / "scripts" / "data_generators"


def _run(script: str, args: list[str], cwd: Path) -> str:
    env = {
        **os.environ,
        "SEED": "1234",
        "MEDIA_JSON": str(cwd / "media.json"),
        "MEDIA_FILES_DIR": str(cwd / "media-files"),
    }
    result = subprocess.run(
        [sys.executable, str(GENERATORS / script), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"{script} failed:\n{result.stderr.decode('utf-8', 'replace')}")
    return result.stdout.decode("utf-8")


def _write(path: Path, content: str) -> str:
    path.write_text(content, encoding="utf-8", newline="")
    return str(path)


@pytest.fixture(scope="module")
def dataset(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    root = tmp_path_factory.mktemp("list-generators")
    users = _write(root / "users.json", _run("generate_users.py", ["8"], root))
    forums = _write(root / "forums.json", _run("generate_forums.py", ["4", users], root))
    memberships = _write(
        root / "forum_memberships.json",
        _run("generate_forum_memberships.py", ["6", forums, users], root),
    )
    posts = _write(
        root / "posts.json",
        _run("generate_posts.py", ["12", users, forums, memberships], root),
    )
    return {"root": str(root), "users": users, "posts": posts}


def test_list_generators_are_byte_identical_across_runs(dataset: dict[str, str]) -> None:
    root = Path(dataset["root"])

    first = _run("generate_user_lists.py", ["12", dataset["users"]], root)
    assert first == _run("generate_user_lists.py", ["12", dataset["users"]], root)
    user_lists = _write(root / "user_lists.json", first)

    list_posts = _run("generate_list_posts.py", ["6", user_lists, dataset["posts"]], root)
    assert list_posts == _run("generate_list_posts.py", ["6", user_lists, dataset["posts"]], root)

    saved = _run("generate_saved_lists.py", ["8", user_lists, dataset["users"]], root)
    assert saved == _run("generate_saved_lists.py", ["8", user_lists, dataset["users"]], root)


def test_seed_makes_random_generators_reproducible(dataset: dict[str, str]) -> None:
    root = Path(dataset["root"])
    args = ["4", dataset["users"]]
    assert _run("generate_forums.py", args, root) == _run("generate_forums.py", args, root)
