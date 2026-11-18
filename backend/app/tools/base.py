"""Tool 계약 (F3001). 모든 Tool은 예외를 밖으로 던지지 않고 ok/data 또는 ok=false/error로 답한다."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

# 실패 코드 (F3001–F3004): 잘못된 입력, 키 오류, 대상 없음, 결과 없음, 외부 장애를 구분한다
INVALID_INPUT = "INVALID_INPUT"
KEY_MISSING = "KEY_MISSING"
KEY_INVALID = "KEY_INVALID"
NOT_FOUND = "NOT_FOUND"
NO_RESULT = "NO_RESULT"
AMBIGUOUS = "AMBIGUOUS"
UPSTREAM_ERROR = "UPSTREAM_ERROR"
NO_INDEX = "NO_INDEX"
NO_EVIDENCE = "NO_EVIDENCE"
INTERNAL = "INTERNAL"

# 인자를 고치면 결과가 달라질 수 있는 실패 (Worker가 LLM 판단 대상으로 삼음, F3021)
RETRYABLE = {NO_RESULT, NOT_FOUND, INVALID_INPUT, NO_EVIDENCE}
# 재시도해도 같은 결과인 치명적 실패 (LLM에 넘기지 않음)
FATAL = {KEY_MISSING, KEY_INVALID, UPSTREAM_ERROR, INTERNAL}


def ok(data: Any, **meta: Any) -> dict:
    out = {"ok": True, "data": data}
    if meta:
        out["meta"] = meta
    return out


def fail(code: str, message: str, **meta: Any) -> dict:
    out = {"ok": False, "error": {"code": code, "message": message}}
    if meta:
        out["meta"] = meta
    return out


@dataclass
class ToolSpec:
    name: str
    description: str            # '기능'이 아니라 '언제 쓰는지'
    parameters: dict            # JSON Schema
    func: Callable[..., dict]
    kind: str = "external"      # external(외부 API 툴) | local(로컬 서버 API 툴)
    source: str = ""
    required: list[str] = field(default_factory=list)

    def public(self) -> dict:
        """Agent에게 넘기는 명세 (이름·설명·입력 스키마만)."""
        return {"name": self.name, "description": self.description, "parameters": self.parameters}

    def openai(self) -> dict:
        return {"type": "function", "function": self.public()}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> ToolSpec:
        self._tools[spec.name] = spec
        return spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self, kind: str | None = None) -> list[ToolSpec]:
        return [t for t in self._tools.values() if kind in (None, t.kind)]

    def describe(self) -> list[dict]:
        return [{**t.public(), "kind": t.kind, "source": t.source} for t in self._tools.values()]

    def call(self, name: str, args: dict | None = None) -> dict:
        """어떤 경우에도 예외를 던지지 않는다. 소요 시간(ms)은 meta.elapsed_ms에 담는다."""
        spec = self._tools.get(name)
        t0 = time.perf_counter()
        if spec is None:
            res = fail(NOT_FOUND, f"등록되지 않은 Tool: {name}")
        else:
            args = args or {}
            missing = [k for k in spec.required if args.get(k) in (None, "")]
            if missing:
                res = fail(INVALID_INPUT, f"필수 입력 누락: {', '.join(missing)}", missing_required=True)
            else:
                try:
                    res = spec.func(**args)
                except TypeError as e:
                    res = fail(INVALID_INPUT, f"잘못된 입력: {e}")
                except Exception:  # noqa: BLE001 원본 오류는 노출하지 않는다 (NF3002)
                    res = fail(INTERNAL, "Tool 실행 중 내부 오류가 발생했습니다.")
        res.setdefault("meta", {})["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        return res


registry = ToolRegistry()
