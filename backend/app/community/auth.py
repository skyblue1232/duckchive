"""회원가입·로그인과 토큰.

- 비밀번호: PBKDF2-HMAC-SHA256 (사용자별 salt, 12만 회). 평문·해시는 응답에 절대 싣지 않는다.
- 토큰: 회원·커뮤니티는 core-api(Spring)로 옮겼고, 로그인 토큰은 core-api 가 발급하는 JWT(HS256)다.
  이 서버는 같은 SECRET_KEY 로 서명·만료·발급자만 검증한다(무상태, 서버 간 세션 공유 없음 — `verify_jwt`).
  예전 형식 `<user_id>.<만료 epoch>.<HMAC 서명>` 은 이관 기간·테스트용으로 계속 받는다.
- HTTP는 `Authorization: Bearer <token>`, WebSocket은 `?token=` 으로 전달한다.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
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


def _b64d(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def verify_jwt(token: str | None) -> str | None:
    """core-api 가 발급한 JWT(HS256) 검증. 유효하면 sub(user_id), 아니면 None. 외부 라이브러리 없이 표준 라이브러리로."""
    if not token or token.count(".") != 2:
        return None
    try:
        h64, p64, s64 = token.split(".")
        header = json.loads(_b64d(h64))
        if header.get("alg") != "HS256":
            return None          # alg=none 등 다른 알고리즘은 거부
        mac = hmac.new(settings.secret_key.encode(), f"{h64}.{p64}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(mac, _b64d(s64)):
            return None
        claims = json.loads(_b64d(p64))
    except (ValueError, TypeError):
        return None
    if claims.get("iss") != "duckchive" or not isinstance(claims.get("exp"), (int, float)) or claims["exp"] < time.time():
        return None
    sub = claims.get("sub")
    return sub if isinstance(sub, str) and sub else None


def verify_token(token: str | None) -> str | None:
    """유효하면 user_id, 아니면 None. JWT(core-api) 먼저, 아니면 예전 형식."""
    if not token:
        return None
    uid = verify_jwt(token)
    if uid:
        return uid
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
    token = _bearer(authorization)
    # 회원 정보는 core-api 에 있으므로 JWT 는 서명만 믿는다. 예전 형식 토큰은 이 서버 DB 의 회원이어야 한다.
    uid = verify_jwt(token)
    if uid:
        return uid
    uid = verify_token(token)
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
