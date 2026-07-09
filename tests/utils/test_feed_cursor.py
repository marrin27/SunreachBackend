import pytest

from app.utils import feed_cursor as fc


def test_encode_decode_feed_cursor():
    cursor = fc.encode_feed_cursor(published_at="2023-07-01T12:00:00Z", entity_id="abc123", entity_type="news")
    decoded = fc.decode_feed_cursor(cursor)
    assert decoded["publishedAt"] == "2023-07-01T12:00:00Z"
    assert decoded["_id"] == "abc123"
    assert decoded["entityType"] == "news"


def test_decode_invalid_cursor():
    with pytest.raises(fc.InvalidFeedCursorError):
        fc.decode_feed_cursor("not-a-valid-cursor!!")


def test_comment_cursor_roundtrip():
    c = fc.encode_comment_cursor(created_at="2023-07-01T12:00:00Z", comment_id="c1")
    decoded = fc.decode_comment_cursor(c)
    assert decoded["createdAt"] == "2023-07-01T12:00:00Z"
    assert decoded["_id"] == "c1"
