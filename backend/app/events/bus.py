"""실행 이벤트 발행/구독 (F3012).

발행하는 쪽은 누가 구독하는지 모른다. 구독자 예외·부재는 메인 Agent 실행에 영향을 주지 않는다.
"""
from __future__ import annotations

import itertools
import logging
import threading
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

log = logging.getLogger("duckchive.events")

# 이벤트 종류
STEP_START = "step_start"
STEP_END = "step_end"
TOOL_REQUEST = "tool_request"
TOOL_RESULT = "tool_result"
LLM_DECISION = "llm_decision"      # LLM이 흐름을 바꾸는 판단 + 이유
REPLAN = "replan"
PLAN_CREATED = "plan_created"      # 계획(작업 목록)
WORKER_DECISION = "worker_decision"
AGENT_MESSAGE = "agent_message"    # Planner/Worker/로깅 Agent 간 메시지
RUN_START = "run_start"
RUN_END = "run_end"


@dataclass
class Event:
    session_id: str
    run_id: str
    type: str
    seq: int
    ts: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


Subscriber = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._subs: list[Subscriber] = []
        self._seq: dict[str, itertools.count] = defaultdict(lambda: itertools.count(1))
        self._lock = threading.Lock()

    def subscribe(self, fn: Subscriber) -> Callable[[], None]:
        with self._lock:
            self._subs.append(fn)

        def unsubscribe() -> None:
            with self._lock:
                if fn in self._subs:
                    self._subs.remove(fn)
        return unsubscribe

    def clear(self) -> None:
        with self._lock:
            self._subs.clear()

    def publish(self, session_id: str, run_id: str, type_: str, payload: dict | None = None) -> Event:
        with self._lock:
            seq = next(self._seq[run_id])
            subs = list(self._subs)
        ev = Event(session_id, run_id, type_, seq,
                   datetime.now(timezone.utc).isoformat(timespec="milliseconds"), payload or {})
        for fn in subs:
            try:
                fn(ev)
            except Exception:  # noqa: BLE001  구독자 오류는 삼킨다
                log.exception("subscriber failed")
        return ev


bus = EventBus()


class Emitter:
    """한 번의 실행(run)에 묶인 발행 도우미."""

    def __init__(self, session_id: str, run_id: str, event_bus: EventBus = bus) -> None:
        self.session_id, self.run_id, self._bus = session_id, run_id, event_bus
        self.collected: list[Event] = []   # 화면 표시용 사본 (구독자와 무관)

    def emit(self, type_: str, **payload: Any) -> Event:
        ev = self._bus.publish(self.session_id, self.run_id, type_, payload)
        self.collected.append(ev)
        return ev
