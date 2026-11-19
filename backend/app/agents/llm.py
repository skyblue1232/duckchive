"""LLM 접근 계층. OpenAI 호환 API(SSAFY GMS 포함). 키가 없거나 호출이 실패하면 None을 돌려주고 규칙 경로로 대체된다."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from ..config import settings


@dataclass
class LLMCounter:
    calls: int = 0
    purposes: list[str] = field(default_factory=list)

    def hit(self, purpose: str) -> None:
        self.calls += 1
        self.purposes.append(purpose)


def available() -> bool:
    return bool(settings.openai_api_key)


def _client():
    from openai import OpenAI
    kw = {"api_key": settings.openai_api_key, "timeout": 20}
    if settings.openai_base_url:
        kw["base_url"] = settings.openai_base_url
    return OpenAI(**kw)


_NO_TEMPERATURE: set[str] = set()   # temperature 를 받지 않는 모델(추론 모델 등)


def _create(**kw):
    """temperature 를 거부하는 모델이면 빼고 한 번 더 보낸다(이후엔 처음부터 뺀다)."""
    model = kw["model"]
    if model in _NO_TEMPERATURE:
        kw.pop("temperature", None)
    try:
        return _client().chat.completions.create(**kw)
    except Exception as e:  # noqa: BLE001
        if "temperature" in kw and "temperature" in str(e):
            _NO_TEMPERATURE.add(model)
            kw.pop("temperature")
            return _client().chat.completions.create(**kw)
        raise


def chat_json(system: str, user: str, counter: LLMCounter | None = None, purpose: str = "") -> dict | None:
    """JSON 객체 응답. 실패/키 없음은 None (원본 오류는 노출하지 않는다)."""
    if not available():
        return None
    try:
        if counter:
            counter.hit(purpose)
        res = _create(
            model=settings.llm_model, temperature=0,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"})
        txt = res.choices[0].message.content or "{}"
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)) if m else None
    except Exception:  # noqa: BLE001
        return None


def chat_text(system: str, user: str, counter: LLMCounter | None = None, purpose: str = "") -> str | None:
    if not available():
        return None
    try:
        if counter:
            counter.hit(purpose)
        res = _create(
            model=settings.llm_model, temperature=0.3,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        return (res.choices[0].message.content or "").strip() or None
    except Exception:  # noqa: BLE001
        return None


def select_tools(system: str, user: str, tools: list[dict], counter: LLMCounter | None = None) -> list[dict] | None:
    """Tool 명세(이름·설명·스키마)만 넘겨 모델이 호출할 Tool을 고르게 한다. [{'name','arguments'}] 또는 None."""
    if not available():
        return None
    try:
        if counter:
            counter.hit("tool_select")
        res = _create(
            model=settings.llm_model, temperature=0, tools=tools, tool_choice="auto",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        calls = res.choices[0].message.tool_calls or []
        return [{"name": c.function.name, "arguments": json.loads(c.function.arguments or "{}")} for c in calls]
    except Exception:  # noqa: BLE001
        return None
