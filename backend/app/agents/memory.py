"""대화 맥락(Memory) (F3010).

보관: 확정된 조건(날짜·시각·고정 키워드 등), 직전 제안(요약), 코스/계획 ID, 최근 턴 요약.
보관하지 않음: Tool 원본 응답(요약만), 사진·개인 일정 제목.
조건이 바뀌면 바뀐 값만 갱신한다.
"""
from __future__ import annotations

import threading
from collections import OrderedDict

MAX_TURNS = 6
MAX_SESSIONS = 200


class SessionMemory:
    def __init__(self) -> None:
        self._d: OrderedDict[str, dict] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, sid: str) -> dict:
        with self._lock:
            if sid not in self._d:
                self._d[sid] = {"conditions": {}, "course_id": None, "plan_id": None, "proposal": None, "turns": []}
                if len(self._d) > MAX_SESSIONS:
                    self._d.popitem(last=False)
            self._d.move_to_end(sid)
            return self._d[sid]

    def update_conditions(self, sid: str, new: dict) -> dict:
        mem = self.get(sid)
        changed = {k: v for k, v in new.items() if v is not None and mem["conditions"].get(k) != v}
        mem["conditions"].update(changed)
        return changed

    def add_turn(self, sid: str, user: str, summary: str) -> None:
        mem = self.get(sid)
        mem["turns"].append({"user": user[:200], "summary": summary[:300]})
        del mem["turns"][:-MAX_TURNS]

    def clear(self, sid: str | None = None) -> None:
        with self._lock:
            self._d.clear() if sid is None else self._d.pop(sid, None)


memory = SessionMemory()
