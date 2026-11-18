"""커뮤니티 API. 읽기는 로그인 없이, 쓰기·반응은 로그인 필요.

반응이 생기면 WebSocket 으로 글 방(room) 구독자와 글쓴이에게 바로 알린다.
"""
from typing import Literal

from fastapi import APIRouter, Depends, Query

from ..community import library, posts
from ..community.auth import current_user, member_user, optional_user
from ..config import settings
from ..community.realtime import hub
from ..schemas import ChallengeIn, CommentIn, PostCreate, PostPatch, SavedCoursesIn

router = APIRouter(prefix="/api/community", tags=["community"])


async def _notify(target: str | None, me: str, kind: str, info: dict, text: str) -> None:
    if target and target != me:
        await hub.to_user(target, {"type": "notify", "kind": kind, "post_id": info["id"],
                                   "post_title": info["title"], "text": text})


@router.get("/boards")
def boards(me: str | None = Depends(optional_user)):
    """게스트도 게시판 이름·글 수는 볼 수 있다. 글 제목·내용은 회원만(MEMBER_ONLY)."""
    out = posts.boards_overview(me)
    locked = settings.member_only and not me
    if locked:
        out = [{**b, "latest": []} for b in out]
    return {"boards": out, "hot_score": posts.HOT_SCORE, "locked": locked}


@router.get("/posts")
def list_posts(board: str | None = None, sort: Literal["latest", "popular"] = "latest", q: str | None = None,
               author: str | None = None, hot: bool = False, before: int | None = None, offset: int = 0,
               limit: int = Query(20, ge=1, le=50), me: str | None = Depends(member_user)):
    return posts.list_posts(me, board, sort, q, author, before, limit, hot, offset)


@router.post("/posts", status_code=201)
def create_post(body: PostCreate, me: str = Depends(current_user)):
    return posts.create_post(me, body.board_id, body.title, body.body, body.payload, body.course_ids, body.anonymous)


@router.get("/posts/{post_id}")
def get_post(post_id: int, me: str | None = Depends(member_user)):
    return {"post": posts.get_post(post_id, me), "comments": posts.list_comments(post_id, me)}


@router.patch("/posts/{post_id}")
def patch_post(post_id: int, body: PostPatch, me: str = Depends(current_user)):
    return posts.update_post(post_id, me, body.model_dump(exclude_unset=True))


@router.delete("/posts/{post_id}", status_code=204)
def delete_post(post_id: int, me: str = Depends(current_user)):
    posts.delete_post(post_id, me)


@router.post("/posts/{post_id}/like")
async def like(post_id: int, me: str = Depends(current_user)):
    post, liked, info = posts.toggle_like(post_id, me)
    if liked:
        await _notify(info["user_id"], me, "like", info, "내 글에 공감이 달렸어요")
    await hub.to_room(post_id, {"type": "post:counts", "post_id": post_id, "counts": post["counts"], "score": post["score"]})
    return post


@router.post("/posts/{post_id}/save")
async def save(post_id: int, me: str = Depends(current_user)):
    post = posts.toggle_save(post_id, me)
    await hub.to_room(post_id, {"type": "post:counts", "post_id": post_id, "counts": post["counts"], "score": post["score"]})
    return post


@router.post("/posts/{post_id}/challenge")
async def challenge(post_id: int, body: ChallengeIn, me: str = Depends(current_user)):
    post, info = posts.set_challenge(post_id, me, body.status)
    if body.status:
        await _notify(info["user_id"], me, "challenge", info,
                      "누군가 챌린지를 완료했어요!" if body.status == "done" else "챌린지에 새 참여자가 생겼어요")
    await hub.to_room(post_id, {"type": "post:counts", "post_id": post_id, "counts": post["counts"], "score": post["score"]})
    return post


@router.get("/posts/{post_id}/comments")
def comments(post_id: int, me: str | None = Depends(member_user)):
    return {"comments": posts.list_comments(post_id, me)}


@router.post("/posts/{post_id}/comments", status_code=201)
async def add_comment(post_id: int, body: CommentIn, me: str = Depends(current_user)):
    created, info, parent_author = posts.add_comment(post_id, me, body.body, body.parent_id, body.anonymous)
    # 구독자에게는 '내 것' 표시 없이 보낸다 (받는 쪽에서 is_me 를 알 수 없으므로)
    public = {**created, "author": {**created["author"], "is_me": False}}
    await hub.to_room(post_id, {"type": "comment:new", "post_id": post_id, "comment": public})
    preview = body.body[:40]
    await _notify(info["user_id"], me, "comment", info, f"새 댓글: {preview}")
    if parent_author and parent_author != info["user_id"]:
        await _notify(parent_author, me, "reply", info, f"새 답글: {preview}")
    return created


@router.delete("/comments/{comment_id}", status_code=204)
async def delete_comment(comment_id: int, me: str = Depends(current_user)):
    post_id = posts.delete_comment(comment_id, me)
    await hub.to_room(post_id, {"type": "comment:deleted", "post_id": post_id, "comment_id": comment_id})


@router.get("/ranking")
def ranking(scope: Literal["posts", "users"] = "posts", period: Literal["week", "month", "all"] = "week",
            board: str | None = None, limit: int = Query(20, ge=1, le=50), me: str | None = Depends(member_user)):
    """점수 높은 순 랭킹. posts: 글 점수 / users: 성덕 점수(글 점수 합 + 챌린지 완료×5)"""
    if scope == "users":
        return {"scope": scope, "period": period, "users": posts.ranking_users(me, period, limit)}
    return {"scope": scope, "period": period, "posts": posts.ranking_posts(me, period, board, limit)}


@router.get("/users/{user_id}")
def profile(user_id: str, me: str | None = Depends(member_user)):
    return {"user": posts.user_profile(user_id, me),
            "posts": posts.list_posts(me, author=user_id, limit=20)["posts"]}


# ---- 코스 담기 ----------------------------------------------------------------

@router.get("/courses")
def community_courses(q: str | None = None, sort: Literal["popular", "latest"] = "popular",
                      me: str | None = Depends(member_user)):
    """커뮤니티 글에 붙은 '코스만' 모아 보기 (여러 개 골라 담기 화면)."""
    return {"courses": library.community_courses(me, q, sort)}


@router.get("/saved-courses")
def saved(me: str = Depends(current_user)):
    return {"courses": library.saved_courses(me)}


@router.post("/saved-courses")
def add_saved(body: SavedCoursesIn, me: str = Depends(current_user)):
    return library.add_saved(me, body.course_ids, body.source_post_id)


@router.post("/saved-courses/remove")
def remove_saved(body: SavedCoursesIn, me: str = Depends(current_user)):
    """여러 개 골라 한 번에 빼기 (DELETE 본문 대신 POST 사용 — 프록시 호환)."""
    return library.remove_saved(me, body.course_ids)
