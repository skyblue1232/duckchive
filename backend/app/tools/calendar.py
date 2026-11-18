"""캘린더 Tool (F3023). 입출력 규격을 먼저 고정하고 구현체(로컬/Google)를 교체한다.

- calendar_list_events(date): 동의한 일정의 점유 시간만 돌려준다 (제목은 로컬 판단용, 피드에는 노출하지 않는다).
- calendar_register_plan(plan_id): plan_id 하나만 받는다. 제목·시각은 저장소에서 읽어 모델이 값을 지어내지 못한다.
"""
from __future__ import annotations

import os
import uuid
from typing import Protocol

from ..config import settings
from ..db import tx
from ..domain import plans as plan_repo
from .base import INVALID_INPUT, KEY_MISSING, NOT_FOUND, UPSTREAM_ERROR, ToolSpec, fail, ok, registry


class CalendarBackend(Protocol):
    name: str

    def list_events(self, date: str) -> list[dict]: ...
    def create_event(self, title: str, date: str, start: str, end: str, plan_id: str) -> dict: ...


class LocalCalendar:
    name = "local"

    def list_events(self, date: str) -> list[dict]:
        with tx() as c:
            rows = c.execute("SELECT * FROM calendar_events WHERE date=? ORDER BY start_time", (date,)).fetchall()
        return [{"id": r["id"], "title": r["title"], "date": r["date"], "start_time": r["start_time"],
                 "end_time": r["end_time"], "source": r["source"]} for r in rows]

    def create_event(self, title, date, start, end, plan_id) -> dict:
        eid = "cal-" + uuid.uuid4().hex[:8]
        with tx() as c:
            c.execute("DELETE FROM calendar_events WHERE plan_id=?", (plan_id,))  # 재등록은 갱신
            c.execute("INSERT INTO calendar_events VALUES(?,?,?,?,?,?,?)", (eid, plan_id, title, date, start, end, "duckchive"))
        return {"id": eid, "title": title, "date": date, "start_time": start, "end_time": end}


class GoogleCalendar:
    """Google Calendar API 구현체. credentials.json(OAuth 클라이언트)과 token.json이 필요하다."""
    name = "google"
    SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

    def _service(self):
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        token = os.getenv("GOOGLE_TOKEN_PATH", "token.json")
        if not os.path.exists(token):
            raise PermissionError("google token missing")
        return build("calendar", "v3", credentials=Credentials.from_authorized_user_file(token, self.SCOPES),
                     cache_discovery=False)

    def list_events(self, date: str) -> list[dict]:
        svc = self._service()
        res = svc.events().list(calendarId="primary", timeMin=f"{date}T00:00:00+09:00",
                                timeMax=f"{date}T23:59:59+09:00", singleEvents=True, orderBy="startTime").execute()
        out = []
        for e in res.get("items", []):
            s, en = e["start"].get("dateTime"), e["end"].get("dateTime")
            if s and en:
                out.append({"id": e["id"], "title": e.get("summary", ""), "date": date, "start_time": s[11:16],
                            "end_time": en[11:16], "source": "google"})
        return out

    def create_event(self, title, date, start, end, plan_id) -> dict:
        svc = self._service()
        body = {"summary": title, "start": {"dateTime": f"{date}T{start}:00+09:00"},
                "end": {"dateTime": f"{date}T{end}:00+09:00"}, "extendedProperties": {"private": {"planId": plan_id}}}
        e = svc.events().insert(calendarId="primary", body=body).execute()
        return {"id": e["id"], "title": title, "date": date, "start_time": start, "end_time": end}


def backend() -> CalendarBackend:
    return GoogleCalendar() if settings.calendar_backend == "google" else LocalCalendar()


def _guard(fn):
    try:
        return fn()
    except PermissionError:
        return fail(KEY_MISSING, "Google 캘린더 인증(token.json)이 없어요. 로컬 일정 저장소로 전환하거나 인증을 진행해 주세요.")
    except ImportError:
        return fail(UPSTREAM_ERROR, "Google 캘린더 라이브러리를 불러오지 못했어요.")
    except Exception:  # noqa: BLE001
        return fail(UPSTREAM_ERROR, "캘린더 서비스에 연결하지 못했어요.")


def calendar_list_events(date: str) -> dict:
    if not date or len(date) != 10:
        return fail(INVALID_INPUT, "date는 YYYY-MM-DD 형식이어야 해요.")
    return _guard(lambda: ok({"date": date, "events": backend().list_events(date)}, backend=backend().name))


def calendar_register_plan(plan_id: str) -> dict:
    plan = plan_repo.get_plan(plan_id)
    if not plan:
        return fail(NOT_FOUND, "해당 계획을 찾을 수 없어요.")
    if not (plan.get("start_time") and plan.get("end_time")):
        return fail(INVALID_INPUT, "계획에 시작·종료 시각이 있어야 캘린더에 등록할 수 있어요.")
    title = "덕질: " + plan["title"]
    return _guard(lambda: ok({"event": backend().create_event(title, plan["visit_date"], plan["start_time"],
                                                              plan["end_time"], plan_id)}, backend=backend().name))


registry.register(ToolSpec(
    name="calendar_list_events", kind="local", source="로컬 일정 저장소 / Google Calendar API",
    description="방문일에 이미 잡힌 일정이 있는지 확인해 가용 시간을 줄여야 할 때 쓴다. 점유된 시간대만 판단에 반영한다.",
    parameters={"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD"}},
                "required": ["date"]}, func=calendar_list_events, required=["date"]))

registry.register(ToolSpec(
    name="calendar_register_plan", kind="local", source="로컬 일정 저장소 / Google Calendar API",
    description="사용자가 확정한 계획을 캘린더에 등록할 때 쓴다. 계획 ID만 넣는다. 제목과 시각은 저장된 계획에서 읽으므로 직접 넣지 않는다.",
    parameters={"type": "object", "properties": {"plan_id": {"type": "string"}}, "required": ["plan_id"]},
    func=calendar_register_plan, required=["plan_id"]))
