"""core-api(Spring) 연동: 공유 JWT 검증 · 내부 코스 API · 요청 ID."""
import base64
import hashlib
import hmac
import json
import time

from app.community.auth import verify_jwt
from app.config import settings


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def make_jwt(sub="u-spring", exp_in=3600, alg="HS256", iss="duckchive", key=None):
    h = _b64(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    p = _b64(json.dumps({"sub": sub, "iss": iss, "iat": int(time.time()), "exp": int(time.time()) + exp_in}).encode())
    k = (key or settings.secret_key).encode()
    s = _b64(hmac.new(k, f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{s}"


def test_verify_jwt_accepts_core_api_token_and_rejects_bad_ones():
    assert verify_jwt(make_jwt()) == "u-spring"
    assert verify_jwt(make_jwt(exp_in=-10)) is None            # 만료
    assert verify_jwt(make_jwt(alg="none")) is None            # 알고리즘 바꿔치기
    assert verify_jwt(make_jwt(iss="other")) is None           # 다른 발급자
    assert verify_jwt(make_jwt(key="x" * 40)) is None          # 다른 키로 서명
    t = make_jwt()
    assert verify_jwt(t[:-2] + ("AA" if not t.endswith("AA") else "BB")) is None  # 서명 변조
    assert verify_jwt("not.a.jwt") is None and verify_jwt(None) is None


def test_member_feature_accepts_jwt_for_user_living_in_core_api(guest):
    """회원 정보가 core-api 에만 있어도(이 서버 DB 에 없음) JWT 만으로 회원 기능을 쓴다."""
    r = guest.get("/api/plans", headers={"Authorization": "Bearer " + make_jwt("u-only-in-spring")})
    assert r.status_code == 200
    assert guest.get("/api/plans", headers={"Authorization": "Bearer " + make_jwt(exp_in=-1)}).status_code in (200, 401)


def test_internal_courses_requires_token_and_batches(guest):
    assert guest.get("/internal/courses?ids=x").status_code == 401
    assert guest.get("/internal/courses?ids=x", headers={"X-Internal-Token": "wrong"}).status_code == 401
    all_ids = [c["id"] for c in guest.get("/api/courses").json()["courses"]][:3]
    assert all_ids, "시드 코스가 있어야 한다"
    r = guest.get("/internal/courses", params={"ids": ",".join(all_ids + ["no-such"])},
                  headers={"X-Internal-Token": settings.internal_token, "X-Request-Id": "trace-abc"})
    assert r.status_code == 200
    assert r.headers["X-Request-Id"] == "trace-abc"               # 요청 ID 가 이어진다
    got = r.json()["courses"]
    assert [c["id"] for c in got] == all_ids                      # 없는 id 는 빠지고 순서 유지
    assert {"title", "mission_count", "places", "place_count", "total_min"} <= set(got[0])
