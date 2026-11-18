from fastapi import APIRouter, Depends

from ..community import messages as repo
from ..community.auth import current_user, get_user
from ..community.realtime import hub
from ..schemas import MessageIn

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.get("")
def threads(me: str = Depends(current_user)):
    return {"threads": repo.threads(me, hub.online), "unread": repo.unread_count(me)}


@router.get("/unread")
def unread(me: str = Depends(current_user)):
    return {"unread": repo.unread_count(me)}


@router.get("/{peer_id}")
async def thread(peer_id: str, before: int | None = None, me: str = Depends(current_user)):
    data = repo.thread(me, peer_id, before)
    data["peer"]["online"] = hub.online(peer_id)
    if data["marked_read"]:
        await hub.to_user(peer_id, {"type": "dm:read", "peer_id": me})
        await hub.to_user(me, {"type": "dm:unread", "unread": repo.unread_count(me)})
    return data


@router.post("", status_code=201)
async def send(body: MessageIn, me: str = Depends(current_user)):
    msg = repo.send(me, body.to, body.body)
    sender = get_user(me)
    await hub.to_user(body.to, {"type": "dm:new", "message": {**msg, "mine": False},
                                "from": {"id": me, "nickname": sender["nickname"]},
                                "unread": repo.unread_count(body.to)})
    await hub.to_user(me, {"type": "dm:new", "message": msg, "from": {"id": me, "nickname": sender["nickname"]}})
    return msg


@router.post("/{peer_id}/read")
async def read(peer_id: str, me: str = Depends(current_user)):
    n = repo.mark_read(me, peer_id)
    if n:
        await hub.to_user(peer_id, {"type": "dm:read", "peer_id": me})
    return {"marked_read": n, "unread": repo.unread_count(me)}
