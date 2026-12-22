import pytest

from app.utils import post_cursor as pc


def test_encode_decode_post_cursor():
    cursor = pc.encode_post_cursor(published_at="2023-07-01T12:00:00Z", entity_id="abc123", entity_type="news")
    decoded = pc.decode_post_cursor(cursor)
    assert decoded["publishedAt"] == "2023-07-01T12:00:00Z"
    assert decoded["_id"] == "abc123"
    assert decoded["entityType"] == "news"


def test_decode_invalid_cursor():
    with pytest.raises(pc.InvalidPostCursorError):
        pc.decode_post_cursor("not-a-valid-cursor!!")


def test_comment_cursor_roundtrip():
    c = pc.encode_comment_cursor(created_at="2023-07-01T12:00:00Z", comment_id="c1")
    decoded = pc.decode_comment_cursor(c)
    assert decoded["createdAt"] == "2023-07-01T12:00:00Z"
    assert decoded["_id"] == "c1"