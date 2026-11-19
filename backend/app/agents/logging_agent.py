"""로깅 서브 Agent (F3013, F3014, F3020).

- 수집·저장: 이벤트를 구독해 세션 단위로 SQLite에 순서대로 덧붙인다. LLM을 호출하지 않는다.
- 판정: 저장된 이벤트를 규칙으로 대조한다(반복 호출, 과다 재계획, 계획 밖 호출, 계획 불일치).
  근거 이벤트가 없으면 '이상 없음'이 아니라 '판정 불가'로 남긴다.
- 진단: 이상으로 판정한 실행에만 LLM으로 원인을 진단한다. 판정과 구분해 저장하며, 실패해도 판정·로그는 남는다.
- 로그는 수정할 수 없다(수정 API 없음). 조회·삭제만 제공한다.
"""
from __future__ import annotations

import json
import logging
from collections import Counter
from datetime import datetime, timezone

from ..config import settings
from ..db import dumps, loads, tx
from ..events import bus as ev
from . import llm

log = logging.getLogger("duckchive.logging_agent")
TOOL_INTENTS = {"plan_before_show", "adjust_course", "check_next_week", "notice_qa", "live_replan", "register_calendar",
                "route_guide", "nearby", "trip_suggest"}


def _g(e, key):
    return e[key] if isinstance(e, dict) else getattr(e, key)


def evaluate_events(events: list, final: bool = True) -> dict:
    """규칙 기반 판정. events는 Event 또는 dict 목록 (순서대로)."""
    evs = [e.to_dict() if hasattr(e, "to_dict") else e for e in events]
    findings: list[dict] = []
    types = Counter(e["type"] for e in evs)
    plan_ev = next((e for e in evs if e["type"] == ev.PLAN_CREATED), None)
    intent = next((e["payload"].get("value") for e in evs
                   if e["type"] == ev.LLM_DECISION and e["payload"].get("decision") == "intent"), None)
    if not evs or (final and types[ev.RUN_END] == 0):
        return {"status": "undeterminable", "findings": [{"code": "NO_BASIS", "message": "실행 종료 이벤트가 없어 판정할 수 없어요."}],
                "counts": dict(types)}
    if intent in TOOL_INTENTS and plan_ev is None:
        return {"status": "undeterminable", "findings": [{"code": "NO_PLAN_EVENT", "message": "계획 이벤트가 없어 계획과 대조할 수 없어요."}],
                "counts": dict(types)}
    planned = set((plan_ev["payload"].get("steps") if plan_ev else None) or [])
    reqs = [e for e in evs if e["type"] == ev.TOOL_REQUEST]
    # 1) 반복 호출: 같은 Tool·같은 입력 (재시도로 입력이 바뀐 것은 다른 호출)
    sig = Counter((e["payload"]["tool"], json.dumps(e["payload"].get("args"), sort_keys=True, ensure_ascii=False)) for e in reqs)
    for (tool, _), n in sig.items():
        if n >= 2:
            findings.append({"code": "REPEATED_CALL", "message": f"{tool}이(가) 같은 입력으로 {n}회 호출됐어요.",
                             "seq": [e["seq"] for e in reqs if e["payload"]["tool"] == tool]})
    # 2) 과다 재계획
    replans = [e for e in evs if e["type"] == ev.REPLAN]
    if len(replans) >= settings.replan_limit:
        findings.append({"code": "EXCESSIVE_REPLAN", "message": f"재계획이 {len(replans)}회로 상한({settings.replan_limit})에 도달했어요.",
                         "seq": [e["seq"] for e in replans]})
    # 3) 계획 밖 호출 (Worker가 판단 이벤트와 함께 고쳐 부른 호출은 제외)
    if plan_ev:
        for e in reqs:
            if e["payload"]["tool"] not in planned and e["payload"].get("attempt", 1) == 1:
                findings.append({"code": "UNPLANNED_CALL", "message": f"계획에 없던 {e['payload']['tool']} 호출이 있어요.",
                                 "seq": [e["seq"]]})
        # 4) 계획 불일치: 계획에 있으나 한 번도 실행(요청 또는 캐시 재사용)되지 않은 Tool
        clarified = any(e["type"] == ev.STEP_END and e["payload"].get("step") == "analyze" and e["payload"].get("clarification")
                        for e in evs)
        done_tools = {e["payload"]["tool"] for e in evs if e["type"] in (ev.TOOL_REQUEST, ev.TOOL_RESULT)}
        # 조건부 Tool(경로·캐시에 따라 부를 수도 안 부를 수도 있는 것)은 '실행 안 됨'을 이상으로 보지 않는다
        optional = set(plan_ev["payload"].get("optional") or [])
        if final and not clarified:
            for s in planned - done_tools - optional:
                findings.append({"code": "PLAN_MISMATCH", "message": f"계획에 있던 {s}이(가) 실행되지 않았어요.", "seq": []})
    return {"status": "anomaly" if findings else "ok", "findings": findings, "counts": dict(types)}


class LoggingAgent:
    name = "logging_agent"

    def __init__(self) -> None:
        self._unsub = None

    def attach(self, bus: ev.EventBus = ev.bus) -> None:
        self.detach()
        self._unsub = bus.subscribe(self.on_event)

    def detach(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    # 수집·저장 (LLM 없음)
    def on_event(self, e: ev.Event) -> None:
        try:
            with tx() as c:
                c.execute("INSERT INTO run_logs(session_id,run_id,seq,type,ts,payload) VALUES(?,?,?,?,?,?)",
                          (e.session_id, e.run_id, e.seq, e.type, e.ts, dumps(e.payload)))
        except Exception:  # noqa: BLE001  저장 실패가 대화를 막지 않는다
            log.exception("log save failed")
            return
        if e.type == ev.RUN_END:
            self._judge_run(e.session_id, e.run_id)

    def _judge_run(self, session_id: str, run_id: str) -> None:
        try:
            events = self.run_events(run_id)
            verdict = evaluate_events(events)
            diagnosis = None
            if verdict["status"] == "anomaly":
                diagnosis = self._diagnose(events, verdict)   # 이상일 때만 LLM
            with tx() as c:
                c.execute("INSERT OR REPLACE INTO run_verdicts VALUES(?,?,?,?,?)",
                          (run_id, session_id, dumps(verdict), dumps(diagnosis) if diagnosis else None,
                           datetime.now(timezone.utc).isoformat()))
        except Exception:  # noqa: BLE001
            log.exception("verdict failed")

    def _diagnose(self, events: list[dict], verdict: dict) -> dict:
        brief = [{"type": e["type"], "payload": {k: v for k, v in e["payload"].items() if k in
                                                  ("tool", "step", "ok", "summary", "decision", "value", "reason", "steps", "n")}}
                 for e in events][:60]
        text = llm.chat_text("너는 Agent 실행 로그 진단가다. 판정 결과와 이벤트를 읽고 어느 Agent(Planner/Worker/메인) 쪽 문제인지, "
                             "무엇을 고치면 되는지 세 문장 이내 한국어로 답해라.",
                             json.dumps({"verdict": verdict, "events": brief}, ensure_ascii=False), purpose="diagnosis")
        if text:
            return {"status": "done", "text": text}
        return {"status": "skipped" if not llm.available() else "failed",
                "text": None, "reason": "LLM 키가 없어 진단을 건너뜀" if not llm.available() else "진단 호출에 실패함"}

    # 조회·삭제 (수정은 제공하지 않는다)
    def run_events(self, run_id: str) -> list[dict]:
        with tx() as c:
            rows = c.execute("SELECT * FROM run_logs WHERE run_id=? ORDER BY seq", (run_id,)).fetchall()
        return [self._row(r) for r in rows]

    @staticmethod
    def _row(r) -> dict:
        return {"id": r["id"], "session_id": r["session_id"], "run_id": r["run_id"], "seq": r["seq"], "type": r["type"],
                "ts": r["ts"], "payload": loads(r["payload"])}

    def list_sessions(self) -> list[dict]:
        with tx() as c:
            rows = c.execute("""SELECT session_id, MIN(ts) started, MAX(ts) last, COUNT(*) events,
                                COUNT(DISTINCT run_id) runs FROM run_logs GROUP BY session_id ORDER BY MAX(id) DESC""").fetchall()
            out = []
            for r in rows:
                first = c.execute("SELECT payload FROM run_logs WHERE session_id=? AND type=? ORDER BY id LIMIT 1",
                                  (r["session_id"], ev.RUN_START)).fetchone()
                statuses = [loads(v["verdict"])["status"] for v in c.execute(
                    "SELECT verdict FROM run_verdicts WHERE session_id=?", (r["session_id"],))]
                out.append({"session_id": r["session_id"], "started": r["started"], "last": r["last"], "events": r["events"],
                            "runs": r["runs"], "first_message": (loads(first["payload"]).get("message") if first else None),
                            "anomalies": statuses.count("anomaly"), "statuses": statuses})
        return out

    def get_session(self, session_id: str) -> dict | None:
        with tx() as c:
            rows = c.execute("SELECT * FROM run_logs WHERE session_id=? ORDER BY id", (session_id,)).fetchall()
            vs = c.execute("SELECT * FROM run_verdicts WHERE session_id=?", (session_id,)).fetchall()
        if not rows:
            return None
        return {"session_id": session_id, "events": [self._row(r) for r in rows],
                "verdicts": [{"run_id": v["run_id"], "verdict": loads(v["verdict"]),
                              "diagnosis": loads(v["diagnosis"]) if v["diagnosis"] else None} for v in vs]}

    def get_verdict(self, run_id: str) -> dict | None:
        with tx() as c:
            v = c.execute("SELECT * FROM run_verdicts WHERE run_id=?", (run_id,)).fetchone()
        return {"run_id": run_id, "verdict": loads(v["verdict"]),
                "diagnosis": loads(v["diagnosis"]) if v["diagnosis"] else None} if v else None

    def delete_session(self, session_id: str) -> bool:
        with tx() as c:
            n = c.execute("DELETE FROM run_logs WHERE session_id=?", (session_id,)).rowcount
            c.execute("DELETE FROM run_verdicts WHERE session_id=?", (session_id,))
        return n > 0


logging_agent = LoggingAgent()
