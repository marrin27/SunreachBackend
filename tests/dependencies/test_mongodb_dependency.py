from app.dependencies import mongodb


async def test_saved_lists_collection_uses_configured_collection_name(monkeypatch):
    class FakeDatabase:
        def __getitem__(self, collection_name):
            return collection_name

    monkeypatch.setattr(
        mongodb.settings,
        "mongo_saved_lists_collection",
        "configured_saved_lists",
    )

    collection = await mongodb.get_saved_lists_collection(db=FakeDatabase())

    assert collection == "configured_saved_lists"
