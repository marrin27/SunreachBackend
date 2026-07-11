from datetime import UTC, date, datetime

from bson import ObjectId

from app.mappers.feed_mapper import build_feed_item


def test_build_feed_item_truncates_pages_for_list_responses():
    entity_id = ObjectId()
    published_at = datetime(2026, 7, 11, 12, 30, tzinfo=UTC)

    item = build_feed_item(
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
    assert item.forum is not None
    assert item.forum.routeSlug == "daily-forum"


def test_build_feed_item_can_include_all_pages_for_detail_responses():
    item = build_feed_item(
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


def test_build_feed_item_defaults_page_count_when_pages_are_missing():
    item = build_feed_item(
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

    assert item.entity["pageCount"] == 1
