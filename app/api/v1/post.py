"""Post read and interaction endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_post_interaction_service, get_post_service
from app.models.post import (
    PostComment,
    PostCommentsPageResponse,
    PostCreateRequest,
    PostDetailResponse,
    PostEntityType,
    PostResponse,
    PostRouteScope,
    PostSource,
)
from app.models.post_interaction import PostInteractionResponse, VoteRequest
from app.services.post_interaction_service import PostInteractionService
from app.services.post_service import PostService

router = APIRouter(prefix="/posts", tags=["post"])


@router.get(
    "",
    response_model=PostResponse,
    status_code=status.HTTP_200_OK,
)
async def get_post(
    source: Annotated[
        PostSource,
        Query(description="Post source: users or forums."),
    ] = "global",
    types: Annotated[
        list[PostEntityType] | None,
        Query(description="Return types. Repeatable: types=news&types=opinion."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostResponse:
    """Return the authenticated user's personalized post page."""
    return await post_service.get_post(
        current_user=current_user,
        source=source,
        types=types,
        limit=limit,
        cursor=cursor,
    )


@router.post(
    "",
    response_model=PostDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_post(
    payload: PostCreateRequest,
    current_user: dict = Depends(get_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostDetailResponse:
    """Create a unified post document."""
    return await post_service.create_post(
        current_user=current_user,
        payload=payload,
    )


@router.get(
    "/{scope}/{handleId}/{postType}/{postId}",
    response_model=PostDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_post_detail(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    current_user: dict | None = Depends(get_optional_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostDetailResponse:
    """Resolve and return a public post route."""
    return await post_service.get_public_detail(
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
        current_user=current_user,
    )


@router.get(
    "/{scope}/{handleId}/{postType}/{postId}/comments",
    response_model=PostCommentsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def list_post_parent_comments(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of comments."),
    ] = 10,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostCommentsPageResponse:
    """Return a page of parent comments for a public post route."""
    return await post_service.list_parent_comments(
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{scope}/{handleId}/{postType}/{postId}/comments/{commentId}/replies",
    response_model=PostCommentsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def list_post_comment_replies(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    commentId: str,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of replies."),
    ] = 10,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostCommentsPageResponse:
    """Return a page of replies for one post parent comment."""
    return await post_service.list_comment_replies(
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
        comment_id=commentId,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{scope}/{handleId}/{postType}/{postId}/comments/{commentId}",
    response_model=PostComment,
    status_code=status.HTTP_200_OK,
)
async def get_post_comment_thread(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    commentId: str,
    replyId: Annotated[
        str | None,
        Query(
            max_length=64,
            description="Reply to include in the returned reply list.",
        ),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostComment:
    """Return one parent comment with its replies, optionally up to `replyId`."""
    return await post_service.get_comment_thread(
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
        comment_id=commentId,
        reply_id=replyId,
        current_user=current_user,
    )


@router.post(
    "/{scope}/{handleId}/{postType}/{postId}/vote",
    response_model=PostInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def vote_post_item(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    payload: VoteRequest,
    current_user: dict = Depends(get_current_user_document),
    post_interaction_service: PostInteractionService = Depends(get_post_interaction_service),
) -> PostInteractionResponse:
    """Register or update the authenticated user's vote for a post item."""
    return await post_interaction_service.vote(
        current_user=current_user,
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
        value=payload.value,
    )


@router.delete(
    "/{scope}/{handleId}/{postType}/{postId}/vote",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_post_item_vote(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    current_user: dict = Depends(get_current_user_document),
    post_interaction_service: PostInteractionService = Depends(get_post_interaction_service),
) -> Response:
    """Remove the authenticated user's vote from a post item."""
    await post_interaction_service.delete_vote(
        current_user=current_user,
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{scope}/{handleId}/{postType}/{postId}/repost",
    response_model=PostInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def repost_post_item(
    scope: PostRouteScope,
    handleId: str,
    postType: PostEntityType,
    postId: str,
    current_user: dict = Depends(get_current_user_document),
    post_interaction_service: PostInteractionService = Depends(get_post_interaction_service),
) -> PostInteractionResponse:
    """Register the authenticated user's repost for a post item."""
    return await post_interaction_service.repost(
        current_user=current_user,
        scope=scope,
        handle_id=handleId,
        post_type=postType,
        post_id=postId,
    )