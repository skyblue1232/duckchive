"""커뮤니티: 로그인·게시글 요약 박스·에타식 댓글·담기 연동·랭킹·쪽지·WebSocket."""
import pytest

from app.community.realtime import hub


@pytest.fixture(autouse=True)
def _hub():
    hub.reset()
    yield
    hub.reset()


def signup(client, username="newduck", nickname="새덕후"):
    r = client.post("/api/auth/signup", json={"username": username, "password": "password123", "nickname": nickname})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}, r.json()["user"]


def login(client, username="tomaduck"):
    r = client.post("/api/auth/login", json={"username": username, "password": "duckduck"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}, r.json()["user"]


# ---- 로그인 ----

def test_signup_login_me_and_errors(client, guest):
    h, user = signup(client)
    assert "password" not in str(user) and user["nickname"] == "새덕후"
    assert client.get("/api/auth/me", headers=h).json()["user"]["id"] == user["id"]
    assert client.post("/api/auth/signup", json={"username": "newduck", "password": "password123", "nickname": "x"}).status_code == 409
    bad = client.post("/api/auth/login", json={"username": "newduck", "password": "wrongpass"})
    assert bad.status_code == 401 and "아이디 또는 비밀번호" in bad.json()["detail"]
    assert guest.get("/api/auth/me").status_code == 401
    assert guest.get("/api/auth/me", headers={"Authorization": "Bearer u-x.1.forged"}).status_code == 401


def test_write_requires_login(guest):
    r = guest.post("/api/community/posts", json={"board_id": "free", "title": "t", "body": "b"})
    assert r.status_code == 401


# ---- 게시판 / 요약 박스 ----

def test_boards_and_typed_summary_boxes(client):
    boards = client.get("/api/community/boards").json()["boards"]
    assert [b["id"] for b in boards] == ["course", "tour", "challenge", "dukku", "free"]
    feed = client.get("/api/community/posts").json()["posts"]
    by_type = {p["type"]: p for p in feed}
    assert by_type["course"]["courses"] and {"mission_count", "places", "total_min"} <= set(by_type["course"]["courses"][0])
    assert {"goal", "rules", "difficulty"} <= set(by_type["challenge"]["payload"])
    assert {"tour_type_label", "work", "scene", "place_name"} <= set(by_type["place"]["payload"])
    assert {"kind_label", "target", "items"} <= set(by_type["dukku"]["payload"])
    assert {"duration", "duration_label"} <= set(by_type["challenge"]["payload"])
    anon = next(p for p in feed if p["author"]["anonymous"])
    assert anon["author"]["id"] is None and anon["author"]["nickname"] == "익명"


def test_course_post_requires_course_and_challenge_requires_goal(client):
    h, _ = signup(client)
    r = client.post("/api/community/posts", headers=h, json={"board_id": "course", "title": "자랑", "body": "본문"})
    assert r.status_code == 400 and "코스" in r.json()["detail"]
    r = client.post("/api/community/posts", headers=h, json={"board_id": "challenge", "title": "챌", "body": "b", "payload": {}})
    assert r.status_code == 400
    r = client.post("/api/community/posts", headers=h, json={
        "board_id": "challenge", "title": "정상 라면", "body": "가자", "payload": {"goal": "정상 가서 라면 먹기", "difficulty": 9,
                                                                             "rules": ["a", "", "b"]}})
    assert r.status_code == 201
    assert r.json()["payload"]["difficulty"] == 3 and r.json()["payload"]["rules"] == ["a", "b"]


def test_pagination_latest_and_popular(client):
    first = client.get("/api/community/posts?limit=5").json()
    assert len(first["posts"]) == 5 and first["next"]["before"]
    second = client.get(f"/api/community/posts?limit=5&before={first['next']['before']}").json()
    assert not {p["id"] for p in first["posts"]} & {p["id"] for p in second["posts"]}
    pop = client.get("/api/community/posts?sort=popular&limit=50").json()["posts"]
    scores = [p["score"] for p in pop]
    assert scores == sorted(scores, reverse=True)


# ---- 댓글 ----

def test_eta_style_anonymous_comments_and_replies(client):
    h_author, _ = signup(client, "writer01", "글쓴이")
    h_a, _ = signup(client, "reader01", "독자1")
    h_b, _ = signup(client, "reader02", "독자2")
    pid = client.post("/api/community/posts", headers=h_author, json={"board_id": "free", "title": "질문", "body": "본문"}).json()["id"]
    c1 = client.post(f"/api/community/posts/{pid}/comments", headers=h_a, json={"body": "첫 댓글"}).json()
    client.post(f"/api/community/posts/{pid}/comments", headers=h_b, json={"body": "둘째"})
    client.post(f"/api/community/posts/{pid}/comments", headers=h_a, json={"body": "다시 나"})
    reply = client.post(f"/api/community/posts/{pid}/comments", headers=h_author, json={"body": "답글", "parent_id": c1["id"]}).json()
    named = client.post(f"/api/community/posts/{pid}/comments", headers=h_b, json={"body": "실명", "anonymous": False}).json()
    cs = client.get(f"/api/community/posts/{pid}/comments", headers=h_a).json()["comments"]
    nicks = [c["author"]["nickname"] for c in cs]
    assert nicks == ["익명1", "익명2", "익명1", "독자2"]
    assert cs[0]["replies"][0]["id"] == reply["id"] and cs[0]["replies"][0]["author"]["nickname"] == "익명(글쓴이)"
    assert cs[0]["author"]["is_me"] and not cs[1]["author"]["is_me"]
    # 삭제: 본인만, 답글 있는 댓글은 '삭제된 댓글' 로 남는다
    assert client.delete(f"/api/community/comments/{c1['id']}", headers=h_b).status_code == 403
    assert client.delete(f"/api/community/comments/{c1['id']}", headers=h_a).status_code == 204
    assert client.delete(f"/api/community/comments/{named['id']}", headers=h_b).status_code == 204
    cs = client.get(f"/api/community/posts/{pid}/comments").json()["comments"]
    assert cs[0]["deleted"] and cs[0]["replies"] and all(c["id"] != named["id"] for c in cs)
    assert client.get(f"/api/community/posts/{pid}").json()["post"]["counts"]["comments"] == 3


# ---- 담기 연동 ----

def test_save_course_post_links_saved_courses_and_bulk_add_remove(client):
    h, _ = signup(client)
    post = next(p for p in client.get("/api/community/posts?board=course").json()["posts"] if len(p["courses"]) >= 2)
    saved = client.post(f"/api/community/posts/{post['id']}/save", headers=h).json()
    assert saved["me"]["saved"] and all(c["saved"] for c in saved["courses"])
    mine = client.get("/api/community/saved-courses", headers=h).json()["courses"]
    assert {c["id"] for c in mine} == {c["id"] for c in post["courses"]}
    assert mine[0]["source_post"]["id"] == post["id"]

    # '코스만' 목록 → 여러 개 골라 담기 (이미 담은 건 건너뜀)
    cc = client.get("/api/community/courses", headers=h).json()["courses"]
    assert all("mission_count" in c and c["source_post"]["id"] for c in cc)
    pick = [c["id"] for c in cc[:4]]
    r = client.post("/api/community/saved-courses", headers=h, json={"course_ids": pick}).json()
    assert r["added"] + r["skipped"] == len(pick)
    total = len(r["courses"])

    # 여러 개 골라 빼기 → 글의 코스가 다 빠지면 글 '담기' 표시도 풀린다
    r = client.post("/api/community/saved-courses/remove", headers=h,
                    json={"course_ids": [c["id"] for c in post["courses"]]}).json()
    assert r["removed"] == len(post["courses"]) and len(r["courses"]) == total - len(post["courses"])
    assert not client.get(f"/api/community/posts/{post['id']}", headers=h).json()["post"]["me"]["saved"]
    assert client.post("/api/community/saved-courses", headers=h, json={"course_ids": ["nope"]}).status_code == 404


def test_course_created_while_logged_in_is_authored_and_attachable(client):
    h, user = signup(client)
    co = client.post("/api/courses", headers=h, json={"title": "내 코스", "category": "daily",
                                                      "missions": [{"title": "미션 하나"}]}).json()
    assert co["creator"]["name"] == user["nickname"]
    r = client.post("/api/community/posts", headers=h, json={"board_id": "course", "title": "자랑", "body": "봐 주세요",
                                                            "course_ids": [co["id"]]})
    assert r.status_code == 201 and r.json()["courses"][0]["id"] == co["id"]


# ---- 반응 · 랭킹 ----

def test_like_challenge_and_ranking_order(client):
    h, me = signup(client)
    ch = client.get("/api/community/posts?board=challenge").json()["posts"][0]
    before = ch["score"]
    p = client.post(f"/api/community/posts/{ch['id']}/like", headers=h).json()
    assert p["me"]["liked"] and p["score"] == before + 3
    p = client.post(f"/api/community/posts/{ch['id']}/challenge", headers=h, json={"status": "done"}).json()
    assert p["me"]["joined"] == "done" and p["score"] == before + 3 + 3 + 5
    p = client.post(f"/api/community/posts/{ch['id']}/like", headers=h).json()
    assert not p["me"]["liked"]
    free = client.get("/api/community/posts?board=free").json()["posts"][0]
    assert client.post(f"/api/community/posts/{free['id']}/challenge", headers=h, json={"status": "joined"}).status_code == 400

    for period in ("week", "all"):
        rp = client.get(f"/api/community/ranking?scope=posts&period={period}").json()["posts"]
        assert [x["rank"] for x in rp] == list(range(1, len(rp) + 1))
        assert [x["score"] for x in rp] == sorted((x["score"] for x in rp), reverse=True)
    ru = client.get("/api/community/ranking?scope=users&period=all", headers=h).json()["users"]
    assert [u["score"] for u in ru] == sorted((u["score"] for u in ru), reverse=True)
    mine = next(u for u in ru if u["id"] == me["id"])
    assert mine["is_me"] and mine["challenges_done"] == 1 and mine["score"] == 5


def test_only_author_can_edit_or_delete(client):
    h1, _ = signup(client, "owner001", "주인")
    h2, _ = signup(client, "other001", "남")
    pid = client.post("/api/community/posts", headers=h1, json={"board_id": "free", "title": "t", "body": "b"}).json()["id"]
    assert client.patch(f"/api/community/posts/{pid}", headers=h2, json={"title": "x"}).status_code == 403
    assert client.patch(f"/api/community/posts/{pid}", headers=h1, json={"title": "새 제목"}).json()["title"] == "새 제목"
    assert client.delete(f"/api/community/posts/{pid}", headers=h2).status_code == 403
    assert client.delete(f"/api/community/posts/{pid}", headers=h1).status_code == 204
    assert client.get(f"/api/community/posts/{pid}").status_code == 404


# ---- 쪽지 ----

def test_messages_threads_unread_and_read(client):
    h_toma, toma = login(client)
    threads = client.get("/api/messages", headers=h_toma).json()
    assert threads["unread"] == 2 and threads["threads"][0]["peer"]["nickname"] == "입덕3일차"
    h_new, new = signup(client)
    sent = client.post("/api/messages", headers=h_new, json={"to": toma["id"], "body": "안녕하세요"}).json()
    assert sent["mine"]
    assert client.get("/api/messages/unread", headers=h_toma).json()["unread"] == 3
    t = client.get(f"/api/messages/{new['id']}", headers=h_toma).json()
    assert t["messages"][-1]["body"] == "안녕하세요" and t["marked_read"] == 1
    assert client.get("/api/messages/unread", headers=h_toma).json()["unread"] == 2
    assert client.post("/api/messages", headers=h_new, json={"to": new["id"], "body": "나"}).status_code == 400


# ---- WebSocket ----

def recv(ws, kind, limit=10):
    for _ in range(limit):
        ev = ws.receive_json()
        if ev["type"] == kind:
            return ev
    raise AssertionError(f"{kind} 이벤트가 오지 않음")


def test_websocket_dm_comment_and_notify(client):
    h_toma, toma = login(client)
    h_new, new = signup(client)
    token_toma = h_toma["Authorization"].split()[1]
    h_photo, _ = login(client, "photocard_kim")
    token_photo = h_photo["Authorization"].split()[1]
    pid = client.get("/api/community/posts?author=" + toma["id"]).json()["posts"][0]["id"]
    with client.websocket_connect(f"/api/ws?token={token_toma}") as ws, client.websocket_connect(f"/api/ws?token={token_photo}") as guest:
        hello = ws.receive_json()
        assert hello["type"] == "hello" and hello["user_id"] == toma["id"] and hello["unread"] == 2
        assert guest.receive_json()["user_id"] == "u-photo"
        guest.send_json({"type": "sub", "post_id": pid})
        guest.send_json({"type": "ping"})
        assert guest.receive_json()["type"] == "pong"       # sub 처리 완료 보장

        client.post("/api/messages", headers=h_new, json={"to": toma["id"], "body": "실시간?"})
        ev = recv(ws, "dm:new")       # photocard_kim 접속으로 presence 가 먼저 올 수 있다
        assert ev["type"] == "dm:new" and ev["message"]["body"] == "실시간?" and ev["unread"] == 3

        client.post(f"/api/community/posts/{pid}/comments", headers=h_new, json={"body": "실시간 댓글"})
        live = guest.receive_json()
        assert live["type"] == "comment:new" and live["comment"]["body"] == "실시간 댓글"
        note = recv(ws, "notify")
        assert note["type"] == "notify" and note["kind"] == "comment" and note["post_id"] == pid


@pytest.mark.anyio
async def test_hub_slow_socket_does_not_block_others():
    import asyncio
    import time

    class Sock:
        def __init__(self, delay=0.0, fail=False):
            self.delay, self.fail, self.got = delay, fail, []

        async def send_json(self, ev):
            await asyncio.sleep(self.delay)
            if self.fail:
                raise RuntimeError("closed")
            self.got.append(ev)

    fast, slow, dead = Sock(), Sock(0.2), Sock(fail=True)
    for s in (fast, slow, dead):
        hub.add("u", s)
    t = time.perf_counter()
    await hub.to_user("u", {"type": "x"})
    assert time.perf_counter() - t < 0.35          # 순차였다면 0.2 × n
    assert fast.got and slow.got and dead not in hub.users["u"]


@pytest.fixture
def anyio_backend():
    return "asyncio"


# ---- 카테고리 체계 (투어·챌린지·코스·덕꾸) ----

def test_category_tree_filter_and_legacy_values(client):
    r = client.get("/api/courses").json()
    assert [c["id"] for c in r["categories"]] == ["tour", "challenge", "course", "dukku"]
    assert all({"category", "subcategory", "category_label", "subcategory_label"} <= set(c) for c in r["courses"])
    tours = client.get("/api/courses?category=tour").json()["courses"]
    assert tours and all(c["category"] == "tour" for c in tours)
    sungji = client.get("/api/courses?category=tour&sub=sungji").json()["courses"]
    assert sungji and all(c["subcategory"] == "sungji" for c in sungji)
    # 예전 값으로 걸러도 새 체계로 해석된다
    assert {c["id"] for c in client.get("/api/courses?category=sungji").json()["courses"]} == {c["id"] for c in sungji}
    longs = client.get("/api/courses?category=challenge&sub=long").json()["courses"]
    assert {c["duration_label"] for c in longs} >= {"12개월", "매년"}
    dk = client.get("/api/courses?category=dukku").json()["courses"]
    assert {c["subcategory"] for c in dk} >= {"combo", "sonminsu"}


def test_create_course_with_new_and_legacy_category(client):
    co = client.post("/api/courses", json={"title": "100일 챌린지", "category": "challenge", "subcategory": "long",
                                           "duration_label": "100일", "missions": [{"title": "하루 한 곡"}]}).json()
    assert (co["category"], co["subcategory"], co["subcategory_label"], co["duration_label"]) == ("challenge", "long", "장기", "100일")
    old = client.post("/api/courses", json={"title": "조합", "category": "combo", "missions": [{"title": "먹기"}]}).json()
    assert (old["category"], old["subcategory"]) == ("dukku", "combo")
    assert client.post("/api/courses", json={"title": "x", "category": "nope", "missions": [{"title": "a"}]}).status_code == 422


def test_legacy_stored_courses_and_boards_are_migrated(client):
    from app.community import posts as post_repo
    from app.db import dumps, loads, tx
    from app.domain import courses as course_repo
    with tx() as c:
        doc = loads(c.execute("SELECT data FROM courses WHERE id='course-sungji-1'").fetchone()[0])
        doc.update(category="sungji", category_label="성지순례")
        doc.pop("subcategory", None)
        c.execute("UPDATE courses SET data=? WHERE id='course-sungji-1'", (dumps(doc),))
        c.execute("INSERT INTO boards VALUES('pilgrim','성지·촬영지','place','',9)")
        c.execute("UPDATE posts SET board_id='pilgrim' WHERE board_id='tour'")
    assert course_repo.migrate_categories() >= 1
    post_repo.ensure_boards()
    co = client.get("/api/courses/course-sungji-1").json()
    assert (co["category"], co["subcategory"]) == ("tour", "sungji")
    assert client.get("/api/community/posts?board=pilgrim").json()["posts"]      # 예전 id 로도 열림
    assert "pilgrim" not in [b["id"] for b in client.get("/api/community/boards").json()["boards"]]


def test_dukku_and_tour_and_long_challenge_payloads(client):
    h, _ = signup(client)
    post = lambda b: client.post("/api/community/posts", headers=h, json=b)  # noqa: E731
    r = post({"board_id": "dukku", "title": "손민수", "body": "b", "payload": {"kind": "sonminsu"}})
    assert r.status_code == 400
    r = post({"board_id": "dukku", "title": "손민수", "body": "b",
              "payload": {"kind": "sonminsu", "target": "공항 패션", "items": ["후드", "", "모자"]}})
    assert r.status_code == 201 and r.json()["payload"]["items"] == ["후드", "모자"] and r.json()["payload"]["kind_label"] == "손민수"
    # 투어: 생카·성지순례는 작품 없이 가능, 촬영지는 작품 필수
    assert post({"board_id": "tour", "title": "생카", "body": "b", "payload": {"tour_type": "saengka", "place_name": "카페"}}).status_code == 201
    assert post({"board_id": "tour", "title": "성지", "body": "b", "payload": {"tour_type": "sungji", "place_name": "골목"}}).status_code == 201
    assert post({"board_id": "tour", "title": "촬영지", "body": "b", "payload": {"tour_type": "filming", "place_name": "골목"}}).status_code == 400
    r = post({"board_id": "challenge", "title": "1년", "body": "b",
              "payload": {"goal": "매달 생카", "duration": "long", "duration_label": "12개월"}})
    assert r.json()["payload"]["duration_label"] == "12개월" and r.json()["payload"]["duration_kind_label"] == "장기"



# ---- 게스트 / 회원 구분 (MEMBER_ONLY) ----

def test_guest_can_browse_free_features_only(guest):
    # 비용이 들지 않는 기능: 도감·코스·내 일정(기기)·메타
    assert guest.get("/api/courses").status_code == 200
    assert guest.get("/api/courses/course-sungji-1").status_code == 200
    assert guest.get("/api/plans").status_code == 200
    meta = guest.get("/api/meta").json()
    assert meta["member_only"] is True
    # 게시판 이름·글 수만, 글 제목은 숨김
    b = guest.get("/api/community/boards").json()
    assert b["locked"] and all(x["latest"] == [] for x in b["boards"]) and b["boards"][0]["total"] > 0
    # 회원 전용: AI 대화(비용) · 커뮤니티 글 · 랭킹 · 실행 로그 · 캘린더 연동
    for method, url, body in [("post", "/api/chat", {"message": "공연 전에 어디까지 갈 수 있어?"}),
                              ("get", "/api/community/posts", None), ("get", "/api/community/posts/1", None),
                              ("get", "/api/community/ranking", None), ("get", "/api/community/courses", None),
                              ("get", "/api/logs", None), ("post", "/api/plans/plan-x/calendar", None)]:
        r = getattr(guest, method)(url, **({"json": body} if body is not None else {}))
        assert r.status_code == 401, url
        assert "회원" in r.json()["detail"] or "로그인" in r.json()["detail"]


def test_guest_websocket_cannot_subscribe_post_room(guest, client):
    with guest.websocket_connect("/api/ws") as ws:
        assert ws.receive_json()["user_id"] is None
        ws.send_json({"type": "sub", "post_id": 1})
        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"
        client.post("/api/community/posts/1/comments", json={"body": "게스트에게 가면 안 됨"})
        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"        # comment:new 가 끼어들지 않음


def test_member_only_off_opens_guest_and_chat_quota(guest, client):
    from app.config import settings
    settings.member_only = False
    assert guest.get("/api/community/posts").status_code == 200
    assert guest.post("/api/chat", json={"message": "안녕"}).status_code == 200
    settings.member_only = True
    settings.chat_per_hour = 2
    assert client.post("/api/chat", json={"message": "안녕"}).status_code == 200
    assert client.post("/api/chat", json={"message": "안녕"}).status_code == 200
    r = client.post("/api/chat", json={"message": "안녕"})
    assert r.status_code == 429 and "1시간에 2번" in r.json()["detail"]
