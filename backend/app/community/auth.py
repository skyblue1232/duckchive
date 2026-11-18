"""회원가입·로그인과 토큰.

- 비밀번호: PBKDF2-HMAC-SHA256 (사용자별 salt, 12만 회). 평문·해시는 응답에 절대 싣지 않는다.
- 토큰: `<user_id>.<만료 epoch>.<HMAC 서명>` — 외부 의존성 없이 서명만 검증한다(JWT와 같은 무상태 방식).
- HTTP는 `Authorization: Bearer <token>`, WebSocket은 `?token=` 으로 전달한다.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
import uuid
from datetime import datetime, timezone

from fastapi import Header, HTTPException

from ..config import settings
from ..db import tx

ITERATIONS = 120_000
USERNAME_RE = re.compile(r"^[a-z0-9_]{4,20}$")


class AuthError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return digest.hex(), salt


def _sign(msg: str) -> str:
    mac = hmac.new(settings.secret_key.encode(), msg.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).rstrip(b"=").decode()


def issue_token(user_id: str) -> str:
    exp = int(time.time()) + settings.token_ttl_hours * 3600
    body = f"{user_id}.{exp}"
    return f"{body}.{_sign(body)}"


def verify_token(token: str | None) -> str | None:
    """유효하면 user_id, 아니면 None."""
    if not token:
        return None
    try:
        uid, exp, sig = token.rsplit(".", 2)
    except ValueError:
        return None
    if not hmac.compare_digest(sig, _sign(f"{uid}.{exp}")):
        return None
    if not exp.isdigit() or int(exp) < time.time():
        return None
    return uid


def public_user(row) -> dict:
    return {"id": row["id"], "username": row["username"], "nickname": row["nickname"], "bio": row["bio"] or ""}


def get_user(user_id: str) -> dict | None:
    with tx() as c:
        row = c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return public_user(row) if row else None


def signup(username: str, password: str, nickname: str) -> dict:
    username = username.strip().lower()
    nickname = nickname.strip()
    if not USERNAME_RE.match(username):
        raise AuthError("아이디는 영문 소문자·숫자·_ 4~20자로 만들어 주세요.")
    if len(password) < 8:
        raise AuthError("비밀번호는 8자 이상이어야 해요.")
    if not 1 <= len(nickname) <= 12:
        raise AuthError("닉네임은 1~12자로 적어 주세요.")
    with tx() as c:
        if c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            raise AuthError("이미 쓰고 있는 아이디예요.", 409)
        if c.execute("SELECT 1 FROM users WHERE nickname=?", (nickname,)).fetchone():
            raise AuthError("이미 쓰고 있는 닉네임이에요.", 409)
        uid = "u-" + uuid.uuid4().hex[:10]
        h, salt = hash_password(password)
        c.execute("INSERT INTO users(id,username,nickname,password_hash,salt,bio,created_at) VALUES(?,?,?,?,?,?,?)",
                  (uid, username, nickname, h, salt, "", datetime.now(timezone.utc).isoformat()))
    return {"token": issue_token(uid), "user": get_user(uid)}


def login(username: str, password: str) -> dict:
    with tx() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (username.strip().lower(),)).fetchone()
    # 아이디 존재 여부를 구분해 알려 주지 않는다 (계정 열거 방지)
    if not row or not hmac.compare_digest(hash_password(password, row["salt"])[0], row["password_hash"]):
        raise AuthError("아이디 또는 비밀번호가 맞지 않아요.", 401)
    return {"token": issue_token(row["id"]), "user": public_user(row)}


def update_profile(user_id: str, nickname: str | None, bio: str | None) -> dict:
    with tx() as c:
        if nickname is not None:
            nickname = nickname.strip()
            if not 1 <= len(nickname) <= 12:
                raise AuthError("닉네임은 1~12자로 적어 주세요.")
            if c.execute("SELECT 1 FROM users WHERE nickname=? AND id<>?", (nickname, user_id)).fetchone():
                raise AuthError("이미 쓰고 있는 닉네임이에요.", 409)
            c.execute("UPDATE users SET nickname=? WHERE id=?", (nickname, user_id))
        if bio is not None:
            c.execute("UPDATE users SET bio=? WHERE id=?", (bio.strip()[:80], user_id))
    return get_user(user_id)


# ---- FastAPI 의존성 -------------------------------------------------------

def _bearer(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def optional_user(authorization: str | None = Header(default=None)) -> str | None:
    uid = verify_token(_bearer(authorization))
    return uid if uid and get_user(uid) else None


def current_user(authorization: str | None = Header(default=None)) -> str:
    uid = optional_user(authorization)
    if not uid:
        raise HTTPException(401, "로그인이 필요해요.")
    return uid


# ---- 게스트 / 회원 구분 ------------------------------------------------------
# 게스트: 홈·도감·코스 보기·내 일정(기기 저장)·성덕/공유 카드 — 비용이 들지 않는 기능
# 회원  : + 토마 AI 대화(LLM·외부 API 호출 비용), 캘린더 연동, 실행 로그, 커뮤니티 글·댓글·랭킹·쪽지

def member_user(authorization: str | None = Header(default=None)) -> str | None:
    """MEMBER_ONLY=true(기본)면 로그인 필수, false 면 누구나(로그인했으면 user_id)."""
    uid = optional_user(authorization)
    if settings.member_only and not uid:
        raise HTTPException(401, "회원 전용 기능이에요. 로그인하면 쓸 수 있어요.")
    return uid


_chat_hits: dict[str, list[float]] = {}


def chat_quota(uid: str | None, key: str) -> None:
    """회원(또는 기기)별 1시간 AI 대화 횟수 제한 — LLM·외부 API 비용 폭주 방지."""
    limit = settings.chat_per_hour
    if limit <= 0:
        return
    now = time.time()
    k = uid or f"device:{key}"
    hits = [t for t in _chat_hits.get(k, []) if now - t < 3600]
    if len(hits) >= limit:
        wait = int(3600 - (now - hits[0])) // 60 + 1
        raise HTTPException(429, f"AI 대화는 1시간에 {limit}번까지예요. 약 {wait}분 뒤에 다시 써 주세요.")
    hits.append(now)
    _chat_hits[k] = hits


def reset_quota() -> None:
    _chat_hits.clear()
