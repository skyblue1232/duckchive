from fastapi import APIRouter, Depends

from ..community import auth
from ..community.messages import unread_count
from ..schemas import LoginIn, ProfilePatch, SignupIn

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", status_code=201)
def signup(body: SignupIn):
    """회원가입 후 바로 로그인 토큰을 준다."""
    return auth.signup(body.username, body.password, body.nickname)


@router.post("/login")
def login(body: LoginIn):
    return auth.login(body.username, body.password)


@router.get("/me")
def me(uid: str = Depends(auth.current_user)):
    return {"user": auth.get_user(uid), "unread_messages": unread_count(uid)}


@router.patch("/me")
def patch_me(body: ProfilePatch, uid: str = Depends(auth.current_user)):
    return {"user": auth.update_profile(uid, body.nickname, body.bio)}
