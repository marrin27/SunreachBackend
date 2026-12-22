from bson import ObjectId

from app.repositories.post_repository import PostRepository


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents
        self.sort_spec = None
        self.limit_value = None

    def sort(self, spec):
        self.sort_spec = spec
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def __aiter__(self):
        async def iterate():
            for document in self.documents:
                yield document

        return iterate()


class FakeForumsCollection:
    def __init__(self, documents=None):
        self.documents = documents or []
        self.last_query = None
        self.last_cursor = None

    def find(self, query):
        self.last_query = query
        self.last_cursor = FakeCursor(self.documents)
        return self.last_cursor


def build_repository(forums_collection):
    return PostRepository(
        posts_collection=None,
        users_collection=None,
        forums_collection=forums_collection,
    )


async def test_find_discover_forums_excludes_ids_in_both_representations():
    collection = FakeForumsCollection([{"_id": "forum-2"}])
    repository = build_repository(collection)
    # Membership IDs may be stored as strings or ObjectIds, so exercise both representations.
    object_id = str(ObjectId())

    result = await repository.find_discover_forums(
        exclude_forum_ids=["forum-1", object_id], limit=5
    )

    assert result == [{"_id": "forum-2"}]
    excluded = collection.last_query["_id"]["$nin"]
    assert "forum-1" in excluded
    assert object_id in excluded
    assert ObjectId(object_id) in excluded
    assert collection.last_cursor.sort_spec == [("memberCount", -1), ("_id", 1)]
    assert collection.last_cursor.limit_value == 5


async def test_find_discover_forums_without_exclusions_uses_an_empty_match():
    collection = FakeForumsCollection([])
    repository = build_repository(collection)

    await repository.find_discover_forums(exclude_forum_ids=[], limit=3)

    assert collection.last_query == {}


async def test_search_forums_escapes_the_query_and_matches_three_fields():
    collection = FakeForumsCollection([{"_id": "forum-1"}])
    repository = build_repository(collection)

    result = await repository.search_forums(query=" a.b ", limit=7)

    assert result == [{"_id": "forum-1"}]
    branches = collection.last_query["$or"]
    assert [list(branch)[0] for branch in branches] == [
        "title",
        "routeSlug",
        "description",
    ]
    assert branches[0]["title"] == {"$regex": r"a\.b", "$options": "i"}
    assert collection.last_cursor.limit_value == 7


async def test_search_forums_returns_nothing_for_a_blank_query():
    collection = FakeForumsCollection([{"_id": "forum-1"}])
    repository = build_repository(collection)

    assert await repository.search_forums(query="   ", limit=7) == []
    assert collection.last_query is None
