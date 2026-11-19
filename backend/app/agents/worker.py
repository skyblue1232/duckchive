"""Worker (F3007, F3021). 작업(Task)을 Tool 호출로 수행한다.

- 평소(정상 경로)에는 LLM을 호출하지 않는다.
- Tool이 '인자를 고치면 결과가 달라질 수 있는' 실패(NO_RESULT/NOT_FOUND/INVALID_INPUT)를 반환했을 때만
  LLM으로 재시도·건너뜀·계획 변경 요청 중 하나를 판단한다 (use_llm=True일 때).
- 치명적 실패(KEY_*/UPSTREAM_ERROR)·필수 인자 누락은 LLM에 넘기지 않는다.
- 재시도는 같은 Tool로만, 상한 횟수 안에서, Planner가 고정한 인자(fixed)는 바꾸지 않는다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..config import settings
from ..events import bus as ev
from ..tools import registry
from ..tools.base import FATAL, RETRYABLE, fail
from . import llm


@dataclass
class Task:
    id: str
    tool: str
    args: dict
    fixed: list[str] = field(default_factory=list)   # Planner가 사용자 조건으로 채운 인자
    purpose: str = ""

    def to_dict(self) -> dict:
        return {"id": self.id, "tool": self.tool, "args": self.args, "fixed": self.fixed, "purpose": self.purpose}


def summarize(res: dict) -> str:
    """로그·화면용 요약. 원본 응답 전체는 남기지 않는다."""
    if res.get("ok"):
        d = res.get("data")
        if not isinstance(d, dict):
            return "성공"
        for k in ("performances", "places", "events", "evidence"):
            if k in d:
                return f"{k} {len(d[k])}건"
        if "minutes" in d:
            return f"도보 {d['minutes']}분 ({d.get('source')})"
        if "sessions" in d:
            return f"회차 {len(d['sessions'])}개"
        return "성공"
    e = res.get("error", {})
    return f"{e.get('code')}: {e.get('message')}"


class Worker:
    def __init__(self, em: ev.Emitter, cache: dict, use_llm: bool, counter: llm.LLMCounter) -> None:
        self.em, self.cache, self.use_llm, self.counter = em, cache, use_llm, counter
        self.cache_hits = 0
        self.reused = 0
        self.calls = 0

    def _key(self, tool: str, args: dict) -> str:
        return tool + json.dumps(args, sort_keys=True, ensure_ascii=False)

    def _call(self, task: Task, args: dict, attempt: int) -> dict:
        key = self._key(task.tool, args)
        if key in self.cache:
            self.cache_hits += 1
            res = self.cache[key]
            self.em.emit(ev.TOOL_RESULT, task_id=task.id, tool=task.tool, ok=res.get("ok"), cached=True,
                         summary=summarize(res), elapsed_ms=0, attempt=attempt,
                         error=res.get("error"))
            return res
        self.em.emit(ev.TOOL_REQUEST, task_id=task.id, tool=task.tool, args=args, attempt=attempt,
                     planned=True if attempt == 1 else False)
        self.calls += 1
        res = registry.call(task.tool, args)
        self.em.emit(ev.TOOL_RESULT, task_id=task.id, tool=task.tool, ok=res.get("ok"), cached=False,
                     summary=summarize(res), elapsed_ms=res.get("meta", {}).get("elapsed_ms"), attempt=attempt,
                     error=res.get("error"), demo=res.get("meta", {}).get("demo"), expected=res.get("meta", {}).get("final"))
        self.cache[key] = res
        return res

    def run(self, task: Task) -> dict:
        args = dict(task.args)
        attempt = 1
        res = self._call(task, args, attempt)
        out = {"task_id": task.id, "tool": task.tool, "attempts": 1, "skipped": False, "change_request": None}
        while not res.get("ok"):
            code = res["error"]["code"]
            # meta.final: Tool 이 '예상된 결과'라고 표시한 실패(예: 너무 가까워 도보로 대신) → 재시도하지 않는다
            if (not self.use_llm or code in FATAL or code not in RETRYABLE or res.get("meta", {}).get("missing_required")
                    or res.get("meta", {}).get("final")
                    or attempt > settings.worker_retry_limit):
                break
            decision = self._decide(task, args, res)
            self.em.emit(ev.WORKER_DECISION, task_id=task.id, tool=task.tool, error_code=code, **decision)
            self.em.emit(ev.AGENT_MESSAGE, sender="worker", to="planner" if decision["action"] == "replan" else "worker",
                         kind=decision["action"], task_id=task.id, reason=decision["reason"])
            if decision["action"] == "retry":
                new = {**args, **{k: v for k, v in (decision.get("args") or {}).items()
                                  if k not in task.fixed and k in registry.get(task.tool).parameters["properties"]}}
                if new == args:      # 바뀐 게 없으면 재시도하지 않는다
                    break
                args, attempt = new, attempt + 1
                out["attempts"] = attempt
                res = self._call(task, args, attempt)
                continue
            if decision["action"] == "skip":
                out["skipped"] = True
            else:
                out["change_request"] = decision["reason"]
            break
        out.update({"ok": res.get("ok", False), "data": res.get("data"), "error": res.get("error"),
                    "meta": res.get("meta", {})})
        return out

    def _decide(self, task: Task, args: dict, res: dict) -> dict:
        err = res["error"]
        spec = registry.get(task.tool)
        sys = ("너는 Tool 실행 담당 Worker다. Tool이 실패했다. JSON만 답해라: "
               '{"action":"retry|skip|replan","args":{수정할 인자},"reason":"한 문장"}. '
               "retry는 같은 Tool을 인자만 고쳐 다시 부르는 것이다. fixed 인자는 바꾸지 마라. 확신이 없으면 skip.")
        user = json.dumps({"tool": task.tool, "description": spec.description, "args": args, "fixed": task.fixed,
                           "error": err, "schema": spec.parameters["properties"]}, ensure_ascii=False)
        r = llm.chat_json(sys, user, self.counter, "worker_decision")
        if r and r.get("action") in ("retry", "skip", "replan"):
            return {"action": r["action"], "args": r.get("args") or {}, "reason": str(r.get("reason", ""))[:200],
                    "source": "llm"}
        # LLM 불가 시 규칙 대체: 장소 검색 결과 없음 → 이름의 앞부분만으로 한 번 더
        if task.tool == "kakao_search_places" and err["code"] == "NO_RESULT" and "query" not in task.fixed:
            q = str(args.get("query", "")).replace("·", " ").split()
            if q and q[0] != args.get("query"):
                return {"action": "retry", "args": {"query": q[0]}, "reason": "검색어를 장소명 앞부분으로 줄여 재시도",
                        "source": "rule"}
        return {"action": "skip", "args": {}, "reason": "인자를 고쳐도 결과가 달라질 근거가 없어 건너뜀", "source": "rule"}
