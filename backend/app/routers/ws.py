"""WebSocket 엔드포인트: ws://<host>/api/ws?token=<로그인 토큰>

쪽지·알림은 로그인 사용자만. 글 방 구독(새 댓글)은 MEMBER_ONLY=false 일 때만 게스트에게도 허용한다.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..community.auth import get_user, verify_token
from ..community.messages import unread_count
from ..community.realtime import hub
from ..config import settings

router = APIRouter()


async def _presence(uid: str, online: bool) -> None:
    """나와 쪽지를 주고받은 상대에게만 접속 상태를 알린다."""
    from ..community.messages import threads
    for t in threads(uid):
        await hub.to_user(t["peer"]["id"], {"type": "presence", "user_id": uid, "online": online})


@router.websocket("/api/ws")
async def ws_endpoint(ws: WebSocket, token: str | None = None):
    uid = verify_token(token)
    if uid and not get_user(uid):
        uid = None
    await ws.accept()
    key = uid or f"guest:{id(ws)}"
    first = hub.add(key, ws)
    await ws.send_json({"type": "hello", "user_id": uid, "unread": unread_count(uid) if uid else 0})
    if uid and first:
        await _presence(uid, True)
    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if kind == "sub" and isinstance(msg.get("post_id"), int) and (uid or not settings.member_only):
                hub.join(ws, msg["post_id"])
            elif kind == "unsub" and isinstance(msg.get("post_id"), int):
                hub.leave(ws, msg["post_id"])
            elif kind == "typing" and uid and isinstance(msg.get("to"), str):
                await hub.to_user(msg["to"], {"type": "dm:typing", "from": uid})
            elif kind == "ping":
                await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        _, last = hub.remove(ws)
        if uid and last:
            await _presence(uid, False)
