# Feed → Post Renaming Plan

## Overview
Replace all instances of "feed" with "post" throughout the codebase while preserving naming conventions (camelCase, snake_case, PascalCase, UPPER_SNAKE_CASE).

---

## 1. File Renames

| Current Path | New Path |
|--------------|----------|
| `app/api/v1/feed.py` | `app/api/v1/post.py` |
| `app/mappers/feed_mapper.py` | `app/mappers/post_mapper.py` |
| `app/models/feed.py` | `app/models/post.py` |
| `app/models/feed_interaction.py` | `app/models/post_interaction.py` |
| `app/repositories/feed_repository.py` | `app/repositories/post_repository.py` |
| `app/repositories/feed_interactions_repository.py` | `app/repositories/post_interactions_repository.py` |
| `app/repositories/feed_comments_repository.py` | `app/repositories/post_comments_repository.py` |
| `app/services/feed_service.py` | `app/services/post_service.py` |
| `app/services/feed_interaction_service.py` | `app/services/post_interaction_service.py` |
| `app/utils/feed_cursor.py` | `app/utils/post_cursor.py` |
| `tests/api/test_feed_endpoints.py` | `tests/api/test_post_endpoints.py` |
| `tests/mappers/test_feed_mapper.py` | `tests/mappers/test_post_mapper.py` |
| `tests/services/test_feed_interaction_service.py` | `tests/services/test_post_interaction_service.py` |
| `tests/utils/test_feed_cursor.py` | `tests/utils/test_post_cursor.py` |

---

## 2. Class Renames (PascalCase)

| Current | New |
|---------|-----|
| `FeedRepository` | `PostRepository` |
| `FeedInteractionsRepository` | `PostInteractionsRepository` |
| `FeedCommentsRepository` | `PostCommentsRepository` |
| `FeedService` | `PostService` |
| `FeedInteractionService` | `PostInteractionService` |
| `FeedEntityType` | `PostEntityType` |
| `FeedContainerType` | `PostContainerType` |
| `FeedRouteScope` | `PostRouteScope` |
| `FeedResponse` | `PostResponse` |
| `FeedItem` | `PostItem` |
| `FeedInteractionResponse` | `PostInteractionResponse` |
| `VoteRequest` | (unchanged - generic) |
| `FeedCommentsRepository` → in comments | `PostCommentsRepository` |

---

## 3. Function/Method Renames (camelCase)

### API Routes (`app/api/v1/post.py` after rename)
| Current | New |
|---------|-----|
| `get_feed` | `get_post` |
| `create_feed` | `create_post` |
| `get_feed_detail` | `get_post_detail` |
| `list_feed_parent_comments` | `list_post_parent_comments` |
| `list_feed_comment_replies` | `list_post_comment_replies` |
| `vote_feed_item` | `vote_post_item` |
| `delete_feed_item_vote` | `delete_post_item_vote` |
| `repost_feed_item` | `repost_post_item` |

### User Endpoints (`app/api/v1/users.py`)
| Current | New |
|---------|-----|
| `list_user_feeds` | `list_user_posts` |

### Forum Endpoints (`app/api/v1/forums.py`)
| Current | New |
|---------|-----|
| `list_forum_feeds` | `list_forum_posts` |

### List Endpoints (`app/api/v1/lists.py`)
| Current | New |
|---------|-----|
| `get_list_feeds` | `get_list_posts` |
| `add_feed_to_list` | `add_post_to_list` |
| `update_list_feed_position` | `update_list_post_position` |
| `delete_list_feed` | `delete_list_post` |

### Services
| Current | New |
|---------|-----|
| `FeedService.create_feed` | `PostService.create_post` |
| `FeedService.get_feed` | `PostService.get_post` |
| `FeedService.get_public_detail` | `PostService.get_public_detail` |
| `FeedService.list_parent_comments` | `PostService.list_parent_comments` |
| `FeedService.list_comment_replies` | `PostService.list_comment_replies` |
| `FeedService.list_user_feeds` | `PostService.list_user_posts` |
| `FeedService.list_forum_feeds` | `PostService.list_forum_posts` |
| `FeedService._list_container_feeds` | `PostService._list_container_posts` |
| `FeedService._build_feed_response` | `PostService._build_post_response` |
| `FeedService._build_feed_detail_response` | `PostService._build_post_detail_response` |
| `FeedService._build_feed_item` | `PostService._build_post_item` |
| `FeedService._build_home_feed_query` | `PostService._build_home_post_query` |
| `FeedService._build_container_feed_query` | `PostService._build_container_post_query` |
| `FeedService._merge_feed_documents` | `PostService._merge_post_documents` |
| `FeedService._resolve_public_feed_document` | `PostService._resolve_public_post_document` |
| `FeedService._can_view_feed` | `PostService._can_view_post` |
| `FeedService._find_visible_reposted_feeds` | `PostService._find_visible_reposted_posts` |
| `FeedService._bad_feed_request` | `PostService._bad_post_request` |
| `FeedService._generate_feed_id` | `PostService._generate_post_id` |

| Current | New |
|---------|-----|
| `FeedInteractionService.vote` | `PostInteractionService.vote` |
| `FeedInteractionService.delete_vote` | `PostInteractionService.delete_vote` |
| `FeedInteractionService.repost` | `PostInteractionService.repost` |
| `FeedInteractionService._resolve_interactable_feed` | `PostInteractionService._resolve_interactable_post` |
| `FeedInteractionService._can_interact_with_feed` | `PostInteractionService._can_interact_with_post` |

### Repositories
| Current | New |
|---------|-----|
| `FeedRepository.insert_feed` | `PostRepository.insert_post` |
| `FeedRepository.find_feeds` | `PostRepository.find_posts` |
| `FeedRepository.find_feed_by_id` | `PostRepository.find_post_by_id` |
| `FeedRepository.find_feeds_by_ids` | `PostRepository.find_posts_by_ids` |
| `FeedRepository.find_by_public_route` | `PostRepository.find_by_public_route` |
| `FeedRepository.find_users_by_ids` | (unchanged) |
| `FeedRepository.find_forums_by_ids` | (unchanged) |
| `FeedRepository.apply_vote_delta` | `PostRepository.apply_vote_delta` |
| `FeedRepository.increment_reposts` | `PostRepository.increment_reposts` |
| `FeedRepository.owner_type_from_scope` | `PostRepository.owner_type_from_scope` |

| Current | New |
|---------|-----|
| `FeedInteractionsRepository.upsert_vote` | `PostInteractionsRepository.upsert_vote` |
| `FeedInteractionsRepository.delete_vote` | `PostInteractionsRepository.delete_vote` |
| `FeedInteractionsRepository.upsert_repost` | `PostInteractionsRepository.upsert_repost` |
| `FeedInteractionsRepository.delete_repost` | `PostInteractionsRepository.delete_repost` |
| `FeedInteractionsRepository.find_active_reposts_by_user_ids` | `PostInteractionsRepository.find_active_reposts_by_user_ids` |

| Current | New |
|---------|-----|
| `FeedCommentsRepository.find_parent_comments` | `PostCommentsRepository.find_parent_comments` |
| `FeedCommentsRepository.find_replies` | `PostCommentsRepository.find_replies` |
| `FeedCommentsRepository.find_comment_by_id` | `PostCommentsRepository.find_comment_by_id` |

### Lists Repository
| Current | New |
|---------|-----|
| `ListsRepository.find_list_feed_by_id` | `ListsRepository.find_list_post_by_id` |
| `ListsRepository.find_list_feed_by_list_and_feed` | `ListsRepository.find_list_post_by_list_and_post` |
| `ListsRepository.find_list_feed_documents_for_list` | `ListsRepository.find_list_post_documents_for_list` |
| `ListsRepository.insert_list_feed` | `ListsRepository.insert_list_post` |
| `ListsRepository.update_list_feed_position` | `ListsRepository.update_list_post_position` |
| `ListsRepository.delete_list_feed` | `ListsRepository.delete_list_post` |

### Mappers
| Current | New |
|---------|-----|
| `build_feed_item` | `build_post_item` |
| `_prepare_feed_pages` | `_prepare_post_pages` |

### Utils
| Current | New |
|---------|-----|
| `encode_feed_cursor` | `encode_post_cursor` |
| `decode_feed_cursor` | `decode_post_cursor` |
| `FeedCursorError` | `PostCursorError` |

---

## 4. Variable/Parameter Renames (snake_case)

### Common Patterns
| Current | New |
|---------|-----|
| `feed_id` | `post_id` |
| `feed_type` | `post_type` |
| `feedId` (in dicts/JSON) | `postId` |
| `feed_ids` | `post_ids` |
| `feed_document` | `post_document` |
| `feed_documents` | `post_documents` |
| `feed_repository` | `post_repository` |
| `feed_service` | `post_service` |
| `feed_interaction_service` | `post_interaction_service` |
| `feed_comments_repository` | `post_comments_repository` |
| `feed_interactions_repository` | `post_interactions_repository` |
| `list_feed_id` | `list_post_id` |
| `list_feed_document` | `list_post_document` |
| `list_feed_documents` | `list_post_documents` |

---

## 5. Constant Renames (UPPER_SNAKE_CASE)

| Current | New |
|---------|-----|
| `feed_id_ALPHABET` | `post_id_ALPHABET` |
| `feed_id_LENGTH` | `post_id_LENGTH` |
| `MAX_feed_id_ATTEMPTS` | `MAX_post_id_ATTEMPTS` |

---

## 6. Module Import Path Updates

All imports referencing renamed modules must be updated:

| Current Import | New Import |
|----------------|------------|
| `from app.api.v1.feed import ...` | `from app.api.v1.post import ...` |
| `from app.mappers.feed_mapper import ...` | `from app.mappers.post_mapper import ...` |
| `from app.models.feed import ...` | `from app.models.post import ...` |
| `from app.models.feed_interaction import ...` | `from app.models.post_interaction import ...` |
| `from app.repositories.feed_repository import ...` | `from app.repositories.post_repository import ...` |
| `from app.repositories.feed_interactions_repository import ...` | `from app.repositories.post_interactions_repository import ...` |
| `from app.repositories.feed_comments_repository import ...` | `from app.repositories.post_comments_repository import ...` |
| `from app.services.feed_service import ...` | `from app.services.post_service import ...` |
| `from app.services.feed_interaction_service import ...` | `from app.services.post_interaction_service import ...` |
| `from app.utils.feed_cursor import ...` | `from app.utils.post_cursor import ...` |
| `router = APIRouter(prefix="/feeds", tags=["feed"])` | `router = APIRouter(prefix="/posts", tags=["post"])` |

---

## 7. API Route Path Changes

| Current | New |
|---------|-----|
| `/feeds` | `/posts` |
| `/feeds/{feedId}` | `/posts/{postId}` |
| `/users/{userId}/feeds` | `/users/{userId}/posts` |
| `/forums/{forumId}/feeds` | `/forums/{forumId}/posts` |
| `/lists/{listId}/feeds` | `/lists/{listId}/posts` |
| `/lists/{listId}/feeds/{feedId}` | `/lists/{listId}/posts/{postId}` |
| `tags=["feed"]` | `tags=["post"]` |

---

## 8. Database Collection Names (Config)

In `app/core/config.py`:
| Current | New |
|---------|-----|
| `mongo_feeds_collection` (default: "feeds") | `mongo_posts_collection` (default: "posts") |
| `mongo_feed_interactions_collection` (default: "feed_interactions") | `mongo_post_interactions_collection` (default: "post_interactions") |
| `mongo_feed_comments_collection` (default: "feed_comments") | `mongo_post_comments_collection` (default: "post_comments") |

**Note**: The alias `MONGO_POSTS_COLLECTION` already exists for `mongo_feeds_collection`. This suggests a previous rename was planned.

---

## 9. Database Index Names (in `app/database/mongodb.py`)

| Current | New |
|---------|-----|
| `uniq_feed_public_route` | `uniq_post_public_route` |
| `idx_feeds_by_container_published` | `idx_posts_by_container_published` |
| `idx_feeds_by_author_published` | `idx_posts_by_author_published` |
| `idx_feeds_by_visibility_type_published` | `idx_posts_by_visibility_type_published` |
| `uniq_interaction_kind_per_user_per_feed` | `uniq_interaction_kind_per_user_per_post` |
| `idx_feed_interactions_feed_kind_value` | `idx_post_interactions_post_kind_value` |
| `idx_feed_interactions_kind_value_user_created` | `idx_post_interactions_kind_value_user_created` |
| `idx_feed_comments_tree_created_id` | `idx_post_comments_tree_created_id` |
| `idx_list_feeds_list_id_position` | `idx_list_posts_list_id_position` |
| `uniq_list_feeds_list_id_feed_id` | `uniq_list_posts_list_id_post_id` |

---

## 10. Model Field Changes

### `app/models/post.py` (was `feed.py`)
| Current Field | New Field |
|---------------|-----------|
| `feedId: str` (in `FeedComment`) | `postId: str` |

### `app/models/list.py`
| Current Field | New Field |
|---------------|-----------|
| `feedId: str` | `postId: str` |
| `feed: dict[str, Any] \| None` | `post: dict[str, Any] \| None` |

### `app/models/post_interaction.py` (was `feed_interaction.py`)
| Current Field | New Field |
|---------------|-----------|
| `feedId: str` | `postId: str` |

---

## 11. Dependency Injection Function Renames (`app/dependencies/services.py`)

| Current | New |
|---------|-----|
| `get_feed_interactions_repository` | `get_post_interactions_repository` |
| `get_feed_comments_repository` | `get_post_comments_repository` |
| `get_feed_repository` | `get_post_repository` |
| `get_feed_interaction_service` | `get_post_interaction_service` |
| `get_feed_service` | `get_post_service` |

Also update MongoDB dependency functions in `app/dependencies/mongodb.py`:
| Current | New |
|---------|-----|
| `get_feeds_collection` | `get_posts_collection` |
| `get_feed_interactions_collection` | `get_post_interactions_collection` |
| `get_feed_comments_collection` | `get_post_comments_collection` |

---

## 12. Router Import Updates

In `app/api/v1/router.py`:
```python
# Current
from app.api.v1.feed import router as feed_router
# New
from app.api.v1.post import router as post_router

# And
api_router.include_router(feed_router)
# New
api_router.include_router(post_router)
```

---

## 13. Test File Updates

All test files must be updated to:
1. Use new import paths
2. Use new class/function names
3. Use new variable names
4. Update test data (e.g., `"feed-1"` → `"post-1"`, `"feedId"` → `"postId"`)
5. Update endpoint URLs in test requests

---

## 14. Script Updates

In `scripts/backfill_news_reputation_scores.py`:
- Update collection references
- Update help text mentioning "feeds.json" → "posts.json"

---

## Execution Strategy (Step-by-Step)

### Phase 1: File Renames & Core Models
1. Rename all files per Section 1
2. Update `app/models/post.py` - class names, field names
3. Update `app/models/post_interaction.py` - class names, field names
4. Update `app/models/list.py` - field names

### Phase 2: Repositories
5. Update `app/repositories/post_repository.py` - class name, method names, variable names
6. Update `app/repositories/post_interactions_repository.py` - class name, method names, variable names
7. Update `app/repositories/post_comments_repository.py` - class name, method names, variable names
8. Update `app/repositories/lists_repository.py` - method names, variable names

### Phase 3: Services
9. Update `app/services/post_service.py` - class name, method names, variable names, constants
10. Update `app/services/post_interaction_service.py` - class name, method names, variable names
11. Update `app/services/list_service.py` - variable names, method calls
12. Update `app/services/user_service.py` - variable names, method calls

### Phase 4: Mappers & Utils
13. Update `app/mappers/post_mapper.py` - function names
14. Update `app/utils/post_cursor.py` - function names, class names, variable names

### Phase 5: API Routes
15. Update `app/api/v1/post.py` - router prefix, tags, function names, parameter names, imports
16. Update `app/api/v1/users.py` - function names, imports
17. Update `app/api/v1/forums.py` - function names, imports
18. Update `app/api/v1/lists.py` - route paths, parameter names, function names, imports
19. Update `app/api/v1/router.py` - import and router inclusion

### Phase 6: Dependencies & Config
20. Update `app/dependencies/services.py` - function names, imports
21. Update `app/dependencies/mongodb.py` - function names, config references
22. Update `app/core/config.py` - field names, defaults
23. Update `app/database/mongodb.py` - index names, collection references

### Phase 7: Tests
24. Update all test files per Section 13

### Phase 8: Scripts & Misc
25. Update `scripts/backfill_news_reputation_scores.py`

### Phase 9: Validation
26. Run lint/typecheck (`ruff check`, `mypy` if configured)
27. Run test suite (`pytest`)
28. Verify no remaining "feed" references (excluding "feedback", "feeder", etc.)

---

## Risk Mitigation

1. **Git commit before each phase** - allows easy rollback
2. **Run tests after each phase** - catch regressions early
3. **Use regex-aware replacement** - avoid false positives like "feedback", "feeder", "feedforward"
4. **Preserve MongoDB collection data** - only rename code references; actual DB migration is separate
5. **Update OpenAPI schema** - regenerate after route changes

---

## Out of Scope

- Actual MongoDB collection renames (requires migration script)
- Frontend code changes
- Documentation outside codebase (README, etc. - but should be updated)
- Environment variable aliases (e.g., `MONGO_POSTS_COLLECTION` already exists)