from app.core.config import Settings


def test_user_lists_collection_default_matches_seed_collection_name():
    field = Settings.model_fields["mongo_user_lists_collection"]

    assert field.default == "user_lists"
