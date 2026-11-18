"""WebSocket 실시간 허브.

한 사용자가 여러 탭/기기로 접속할 수 있으므로 user_id -> 소켓 집합으로 관리한다.
게시글 상세 화면은 `sub` 메시지로 해당 글 방(room)에 들어가 새 댓글을 즉시 받는다.

서버 → 클라이언트 이벤트(type)
  hello        접속 확인 + 안 읽은 쪽지 수
  dm:new       새 쪽지 (받는 사람·보낸 사람의 다른 탭 모두)
  dm:read      상대가 내 쪽지를 읽음
  dm:typing    상대가 입력 중
  comment:new  구독 중인 글의 새 댓글
  notify       내 글/댓글에 생긴 반응 알림 (댓글·답글·공감·챌린지 참여)
  presence     쪽지 상대의 접속 상태 변화
클라이언트 → 서버: sub / unsub / typing / ping
"""
from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

from fastapi import WebSocket

log = logging.getLogger("duckchive.realtime")


class Hub:
    def __init__(self) -> None:
        self.users: dict[str, set[WebSocket]] = defaultdict(set)
        self.rooms: dict[int, set[WebSocket]] = defaultdict(set)
        self.sock_user: dict[WebSocket, str] = {}
        self.sock_rooms: dict[WebSocket, set[int]] = defaultdict(set)

    # ---- 연결 관리 ----
    def add(self, uid: str, ws: WebSocket) -> bool:
        first = not self.users[uid]
        self.users[uid].add(ws)
        self.sock_user[ws] = uid
        return first

    def remove(self, ws: WebSocket) -> tuple[str | None, bool]:
        uid = self.sock_user.pop(ws, None)
        for pid in self.sock_rooms.pop(ws, set()):
            self.rooms[pid].discard(ws)
            if not self.rooms[pid]:
                self.rooms.pop(pid, None)
        last = False
        if uid:
            self.users[uid].discard(ws)
            if not self.users[uid]:
                self.users.pop(uid, None)
                last = True
        return uid, last

    def join(self, ws: WebSocket, post_id: int) -> None:
        self.rooms[post_id].add(ws)
        self.sock_rooms[ws].add(post_id)

    def leave(self, ws: WebSocket, post_id: int) -> None:
        self.rooms[post_id].discard(ws)
        self.sock_rooms[ws].discard(post_id)

    def online(self, uid: str) -> bool:
        return bool(self.users.get(uid))

    # ---- 전송 ----
    async def _send_all(self, sockets, event: dict) -> None:
        """느린/끊긴 소켓 하나가 전체 전송을 막지 않도록 동시에 보내고 실패한 소켓은 정리한다."""
        sockets = list(sockets)
        if not sockets:
            return
        results = await asyncio.gather(*(s.send_json(event) for s in sockets), return_exceptions=True)
        for s, r in zip(sockets, results):
            if isinstance(r, Exception):
                log.info("drop socket: %s", r)
                self.remove(s)

    async def to_user(self, uid: str, event: dict, exclude: WebSocket | None = None) -> None:
        await self._send_all([s for s in self.users.get(uid, ()) if s is not exclude], event)

    async def to_room(self, post_id: int, event: dict) -> None:
        await self._send_all(self.rooms.get(post_id, ()), event)

    def reset(self) -> None:
        self.__init__()


hub = Hub()
