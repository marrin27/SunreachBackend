from datetime import UTC, date, datetime

from bson import ObjectId

from app.mappers.post_mapper import build_post_item


def test_build_post_item_truncates_pages_for_list_responses():
    entity_id = ObjectId()
    published_at = datetime(2026, 7, 11, 12, 30, tzinfo=UTC)

    item = build_post_item(
        entity_type="news",
        document={
            "_id": entity_id,
            "publicId": "news-1",
            "publishedAt": published_at,
            "createdOn": date(2026, 7, 11),
            "newsData": {
                "pages": [
                    {"title": "First page"},
                    {"title": "Second page"},
                ]
            },
        },
        author_doc={
            "_id": "author-1",
            "displayName": "Author One",
            "handle": "@author",
            "initials": "AO",
        },
        forum_doc={
            "_id": "forum-1",
            "title": "Daily Forum",
            "routeSlug": "daily-forum",
        },
    )

    assert item.entityId == str(entity_id)
    assert item.publicId == "news-1"
    assert item.publishedAt == published_at.isoformat()
    assert item.entity["createdOn"] == "2026-07-11"
    assert item.entity["pageCount"] == 2
    assert item.entity["newsData"]["pages"] == [{"title": "First page"}]
    assert item.author is not None
    assert item.author.id == "author-1"
    assert item.author.handle == "author"
    assert item.forum is not None
    assert item.forum.routeSlug == "daily-forum"


def test_build_post_item_can_include_all_pages_for_detail_responses():
    item = build_post_item(
        entity_type="opinion",
        document={
            "_id": "opinion-1",
            "publicId": "opinion-public-1",
            "publishedAt": "2026-07-11T12:30:00+00:00",
            "opinionData": {
                "pages": [
                    {"title": "First"},
                    {"title": "Second"},
                ]
            },
        },
        author_doc=None,
        forum_doc=None,
        include_all_pages=True,
    )

    assert item.entityType == "opinion"
    assert item.entity["pageCount"] == 2
    assert item.entity["opinionData"]["pages"] == [
        {"title": "First"},
        {"title": "Second"},
    ]
    assert item.author is None
    assert item.forum is None


def test_build_post_item_defaults_page_count_when_pages_are_missing():
    item = build_post_item(
        entity_type="news",
        document={
            "_id": "news-2",
            "publicId": "news-public-2",
            "publishedAt": "2026-07-11T12:30:00+00:00",
            "newsData": {},
        },
        author_doc=None,
        forum_doc=None,
    )

    assert item.entity["pageCount"] == 0


def test_build_post_item_strips_at_from_author_handle():
    item = build_post_item(
        entity_type="news",
        document={
            "_id": "news-3",
            "publicId": "news-public-3",
            "publishedAt": "2026-07-11T12:30:00+00:00",
            "newsData": {},
        },
        author_doc={
            "_id": "author-2",
            "displayName": "Author Two",
            "handle": "@DeskEditor",
        },
        forum_doc=None,
    )

    assert item.author is not None
    assert item.author.handle == "DeskEditor"


def test_build_post_item_falls_back_to_handle_without_at():
    item = build_post_item(
        entity_type="news",
        document={
            "_id": "news-4",
            "publicId": "news-public-4",
            "publishedAt": "2026-07-11T12:30:00+00:00",
            "newsData": {},
        },
        author_doc={"_id": "author-3", "displayName": "Author Three"},
        forum_doc=None,
    )

    assert item.author is not None
    assert item.author.handle == "user"