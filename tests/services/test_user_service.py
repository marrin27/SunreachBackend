from app.services.user_service import UserService


class FakeUsersRepository:
    def __init__(self, users):
        self.users = users
        self.limit = None

    async def find_featured_users(self, limit):
        self.limit = limit
        return self.users


async def test_list_featured_sources_returns_profile_navigable_user_fields():
    repository = FakeUsersRepository(
        [
            {
                "_id": "canonical-user-id",
                "handleNormalized": "registered_handle",
                "displayName": "Registered user",
                "initials": "RU",
            },
            {"_id": "user-without-handle", "displayName": "Not navigable"},
        ]
    )
    service = UserService(
        users_repository=repository,
        post_repository=None,
        subscriptions_repository=None,
    )

    sources = await service.list_featured_sources()

    assert repository.limit == 3
    assert [source.model_dump() for source in sources] == [
        {
            "id": "canonical-user-id",
            "handle": "@registered_handle",
            "displayName": "Registered user",
            "initials": "RU",
            "avatarUrl": None,
            "bio": "",
        }
    ]
