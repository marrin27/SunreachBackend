"""Public profile news query and forum route resolution."""

from app.repositories.post_repository import PostRepository
from app.services.user_service import UserService


class _FakeForums:
    def __init__(self):
        self.query = None

    async def find_one(self, query):
        self.query = query
        return {"_id": "f1"}


def test_public_profile_news_excludes_forum_posts():
    query = UserService._build_public_news_query("user-1")

    assert query["authorId"] == "user-1"
    assert query["container.type"] == "user"
    assert query["visibility.scope"] == "global"
    assert query["status"] == "published"


async def test_forum_route_resolves_by_slug_or_id():
    repository = PostRepository.__new__(PostRepository)
    repository.forums_collection = _FakeForums()

    await repository.find_forum_by_forum_id("cffb6c78978f50cac2c6eed9")

    clauses = repository.forums_collection.query["$or"]
    assert {"routeSlug": "cffb6c78978f50cac2c6eed9"} in clauses
    assert len(clauses) > 1
