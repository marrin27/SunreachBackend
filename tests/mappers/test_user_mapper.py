from app.mappers.user_mapper import build_public_user_profile


def test_build_public_user_profile_applies_public_defaults():
    profile = build_public_user_profile(
        {
            "_id": "user-1",
            "name": "Ada Lovelace",
            "handleNormalized": "ada",
            "avatarUrl": "  ",
            "stats": {
                "following": "7",
                "followers": -2,
                "posts": "bad",
                "forumMemberships": "3",
            },
            "reputation": "bad",
            "highlights": ["featured", None, 42],
            "tags": "not-a-list",
        }
    )

    assert profile.id == "user-1"
    assert profile.displayName == "Ada Lovelace"
    assert profile.handle == "ada"
    assert profile.initials == "AL"
    assert profile.avatarUrl is None
    assert profile.stats.following == 7
    assert profile.stats.followers == 0
    assert profile.stats.posts == 0
    assert profile.stats.forumMemberships == 3
    assert profile.reputation == 0
    assert profile.highlights == ["featured", "42"]
    assert profile.tags == []


def test_build_public_user_profile_returns_handle_without_at():
    profile = build_public_user_profile(
        {
            "_id": "user-2",
            "displayName": "Reporter One",
            "handle": "reporter",
            "initials": "R1",
            "isVerified": True,
            "avatarColor": "#111827",
        }
    )

    assert profile.handle == "reporter"
    assert profile.initials == "R1"
    assert profile.isVerified is True
    assert profile.avatarColor == "#111827"


def test_build_public_user_profile_strips_at_from_stored_handle():
    profile = build_public_user_profile(
        {
            "_id": "user-3",
            "displayName": "Desk Editor",
            "handle": "@DeskEditor",
        }
    )

    assert profile.handle == "DeskEditor"
