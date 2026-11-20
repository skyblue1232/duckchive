"""대표 시나리오 검증 기록 생성 (요구사항 4.7 · 제출물 '검증 결과' · '실행 로그 샘플').

실행: pnpm verify:api   (또는 cd backend && .venv/Scripts/python scripts/verify_scenarios.py --out ../docs/verification.md)

요청마다 최종 응답 · 실행 단계 · Tool 호출 이력 · 재계획 여부 · 처리 시간 · 로깅 Agent 판정을 남기고,
기대한 동작과 실제 동작을 자동으로 대조한다. 대표 요청 1건과 재계획 사례는 전체 실행 로그를 덧붙인다.
키가 없으면 기본 데이터(DEMO_MODE)로 동작한다 — 결과 머리에 실행 환경을 적는다.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app import tools  # noqa: E402,F401
from app.agents import engine  # noqa: E402
from app.agents.logging_agent import logging_agent  # noqa: E402
from app.agents.memory import memory  # noqa: E402
from app.config import settings  # noqa: E402
from app.domain import courses  # noqa: E402
from app.events.bus import bus  # noqa: E402
from app.tools import notices  # noqa: E402

TODAY = date(2026, 11, 18)
CTX = {"course_id": "course-saengka-3"}

settings.db_path = str(Path(tempfile.mkdtemp()) / "verify.sqlite3")
courses.seed_if_empty()
notices.ensure_index()
bus.clear()
logging_agent.attach(bus)


def tools_of(r):
    return [e["payload"] for e in r["steps"] if e["type"] == "tool_result"]


def step_names(r):
    return [e["payload"]["step"] for e in r["steps"] if e["type"] == "step_start"]


# (이름, 경우, 메시지, 준비, 기대 설명, 기대 확인 함수)
CASES = [
    ("S1", "제약을 한 번에 충족", "토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", None,
     "재계획 없이 4곳 가능, 출발 한계·판단 근거·확정 제안을 함께 제시",
     lambda r: r.get("judgement") == "ok" and r["replans"] == 0 and len(r["feasible"]) == 4 and bool(r["proposal"])),
    ("S2", "재계획이 필요한 요청", "토요일 15시 20분부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", None,
     "시간이 모자라 미션을 줄여 다시 짜고(재계획 1~3회), 이미 확보한 결과는 다시 부르지 않음",
     lambda r: r.get("judgement") == "ok" and 1 <= r["replans"] <= 3 and r["meta"]["reused_results"] > 0 and bool(r["dropped"])),
    ("S3", "재계획 상한에 도달", "토요일 16시 50분부터 움직여. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", None,
     "상한(3회)에서 멈추고 사유와 조건 조정 질문, 로깅 Agent 가 과다 재계획(EXCESSIVE_REPLAN)으로 판정",
     lambda r: r.get("limit_reached") and r["replans"] == settings.replan_limit
     and any(f["code"] == "EXCESSIVE_REPLAN" for f in (r.get("verdict") or {}).get("verdict", {}).get("findings", []))),
    ("S4", "Tool 하나가 실패", "토요일 12시부터 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", "no_demo",
     "외부 API 키 없음(KEY_MISSING) → 서비스는 멈추지 않고 판단 보류 + 설정 안내, 재계획하지 않음",
     lambda r: r.get("judgement") == "hold" and bool(r.get("setup_hint")) and r["replans"] == 0 and r["feasible"] == []),
    ("S5", "Tool 이 필요 없는 요청", "안녕! 뭐 할 수 있어?", None,
     "의도 smalltalk, Tool 호출 0회",
     lambda r: r["intent"] == "smalltalk" and r["meta"]["tool_calls"] == 0),
    ("S6", "조건이 모자라 되묻기", "공연 전에 어디까지 갈 수 있어? 리센느", None,
     "날짜·입장·출발 시각이 없어 Tool 을 부르기 전에 되물음",
     lambda r: r.get("needs_clarification") and not any(e["type"] == "tool_request" for e in r["steps"])),
    ("S7", "후속 요청(조건 하나만 변경)", "입장은 17:00으로 바꿔줘. 공연 전에 어디까지 갈 수 있어?", "followup",
     "입장 시각만 17:00 으로 바뀌고 날짜·출발 시각은 유지",
     lambda r: r["conditions"].get("entry_time") == "17:00" and r["conditions"].get("start_time") == "12:00"),
    ("S8", "공지 근거 질문", "포토존에서 영상도 찍어도 돼?", None,
     "주최 공지 문장을 근거로 답하고 근거 공지(출처·날짜)를 함께 제시",
     lambda r: bool(r.get("evidence"))),
]


def run_case(cid, msg, prep, mode):
    sid = f"verify-{cid}-{mode}"
    memory.clear(sid)
    old_demo = settings.demo_mode
    try:
        if prep == "no_demo":
            settings.demo_mode = False
        if prep == "followup":
            engine.chat(sid, "토요일 12시부터 가능해. 리센느 공연 전에 어디까지 갈 수 있어? 17:30 입장", dict(CTX), mode, False, TODAY)
        return engine.chat(sid, msg, dict(CTX), mode, False, TODAY)
    finally:
        settings.demo_mode = old_demo


def summarize(r):
    tl = []
    for p in tools_of(r):
        tl.append(f"{p['tool']}{'' if p['ok'] else ' ✗' + ((p.get('error') or {}).get('code') or '')}{' (재사용)' if p.get('cached') else ''}")
    return tl


def compact(payload: dict) -> str:
    s = json.dumps(payload, ensure_ascii=False, default=str)
    return s if len(s) <= 220 else s[:217] + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    out: list[str] = []
    w = out.append
    keys = settings.key_status() if hasattr(settings, "key_status") else {}
    w("# 검증 결과 — 대표 시나리오 (4.7)\n")
    w(f"- 생성: `pnpm verify:api` · {datetime.now():%Y-%m-%d %H:%M} · 기준일 {TODAY} · 코스 `{CTX['course_id']}`")
    w(f"- 환경: 키 상태 {json.dumps(keys, ensure_ascii=False)} · 기본 데이터 모드 {settings.demo_mode} · 재계획 상한 {settings.replan_limit}")
    w("- 답변 방식: 사용자 화면 **깊게 탐색하기**(`mode=pw`, Planner·Worker + 로깅 Agent 검증) 기준으로 기록하고, **일반 채팅**(`mode=basic`) 처리 시간을 함께 적었다.\n")

    w("## 1. 요약\n")
    w("| # | 경우 | 기대한 동작 | 실제 판단 | 재계획 | Tool 호출 | 처리 시간(깊게/일반) | 로깅 판정 | 결과 |")
    w("|---|---|---|---|---|---|---|---|---|")
    details = []
    full_logs = {}
    for cid, kind, msg, prep, expect, check in CASES:
        r = run_case(cid, msg, prep, "pw")
        rb = run_case(cid, msg, prep, "basic")
        ok = bool(check(r))
        v = (r.get("verdict") or {}).get("verdict", {}).get("status", "-")
        judge = r.get("judgement") or r["intent"]
        w(f"| {cid} | {kind} | {expect} | {judge} | {r['replans']} | {r['meta']['tool_calls']} | "
          f"{r['meta']['elapsed_ms']}ms / {rb['meta']['elapsed_ms']}ms | {v} | {'일치' if ok else '**차이**'} |")
        details.append((cid, kind, msg, expect, ok, r))
        if cid in ("S1", "S2"):
            full_logs[cid] = r

    w("\n- 처리 시간(NF3005): 대표 요청은 모두 위 표의 시간 안에 끝난다. 실제 외부 API·LLM 을 켜면 호출 대기만큼 늘어난다.")
    w("- 로깅 판정 `undeterminable`(판정 불가)은 Tool 을 부르기 전에 되물어 계획 이벤트가 없는 실행에 붙는다. "
      "근거 이벤트가 없으면 '이상 없음'이 아니라 '판정 불가'로 남기라는 F3020 요구대로의 결과다.")
    w("- 키가 없는 환경에서는 S3 의 원인 진단(LLM)을 건너뛰고 그 사실을 남긴다. 판정과 실행 로그는 그대로 남는다.\n")

    w("## 2. 요청별 기록\n")
    for cid, kind, msg, expect, ok, r in details:
        w(f"### {cid}. {kind}\n")
        w(f"- **요청**: {msg}")
        w(f"- **실행 단계**: {' → '.join(step_names(r)) or '-'}")
        tl = summarize(r)
        w(f"- **Tool 호출 이력**: {', '.join(tl) if tl else '없음'}")
        rp = [e["payload"] for e in r["steps"] if e["type"] == "replan"]
        w(f"- **재계획**: {len([p for p in rp if p.get('n')])}회" + (f" — " + "; ".join(str(p.get('reason', '')) for p in rp) if rp else ""))
        vd = (r.get("verdict") or {}).get("verdict", {})
        fnd = ", ".join(f["code"] for f in vd.get("findings", [])) or "없음"
        w(f"- **로깅 Agent 판정**: {vd.get('status', '-')} (경고: {fnd})" + (f" · 진단: {r['verdict'].get('diagnosis', {}).get('text') or r['verdict'].get('diagnosis', {}).get('reason')}" if (r.get('verdict') or {}).get('diagnosis') else ""))
        w(f"- **기대한 동작**: {expect}")
        w(f"- **실제와 차이**: {'없음 (기대와 일치)' if ok else '있음 — 아래 응답과 실행 로그 확인'}")
        w("- **최종 응답**:\n")
        w("> " + r["reply"].replace("\n", "\n> ") + "\n")

    w("## 3. 실행 로그 샘플\n")
    titles = {"S1": "대표 요청 1건의 전체 실행 로그 (S1, 한 번에 충족)", "S2": "재계획이 발생한 사례의 전체 실행 로그 (S2)"}
    for cid, r in full_logs.items():
        w(f"### {titles[cid]}\n")
        w(f"`session_id={r['meta']['session_id']}` · `run_id={r['meta']['run_id']}` · 이벤트 {len(r['steps'])}개 (발생 순서)\n")
        w("| seq | 이벤트 | 내용 |")
        w("|---|---|---|")
        for e in r["steps"]:
            w(f"| {e.get('seq', '')} | `{e['type']}` | {compact(e.get('payload') or {}).replace('|', '/')} |")
        w("")

    w("## 4. 구조 변경 전후 비교 (F3021)\n")
    w("일반 채팅 = 단일 흐름(`basic`), 깊게 탐색하기 = Planner·Worker(`pw`). Worker 의 LLM 판단을 끈 경우와 켠 경우를 함께 잰다.\n")
    w("| 요청 | 구성 | 판단 | 재계획 | Tool | LLM | 시간(ms) | 로깅 판정 |")
    w("|---|---|---|---|---|---|---|---|")
    configs = [("단일 흐름 (일반 채팅)", "basic", False), ("P·W, Worker LLM 끔", "pw", False), ("P·W, Worker LLM 켬 (깊게 탐색하기)", "pw", True)]
    for cid, kind, msg, prep, *_ in CASES[:5]:
        for cname, mode, wl in configs:
            sid = f"cmp-{cid}-{mode}-{wl}"
            memory.clear(sid)
            old_demo = settings.demo_mode
            settings.demo_mode = prep != "no_demo"
            try:
                r = engine.chat(sid, msg, dict(CTX), mode, wl, TODAY)
            finally:
                settings.demo_mode = old_demo
            m = r["meta"]
            v = (r.get("verdict") or {}).get("verdict", {}).get("status", "-")
            w(f"| {kind} | {cname} | {r.get('judgement') or r['intent']} | {r['replans']} | {m['tool_calls']} | {m['llm_calls']} | {m['elapsed_ms']} | {v} |")
    if not settings.openai_api_key:
        w("\n> LLM 키가 없는 환경이라 LLM 호출 수가 모두 0 이다. 키를 넣고 `pnpm verify:api` 를 다시 돌리면 분석·계획·Worker 판단 호출이 집계된다. "
          "Worker 가 재시도할 수 있는 실패에서만 LLM 을 부르는지는 가짜 LLM 으로 `test_worker_llm_only_for_retryable_failures` · `test_worker_llm_off_never_calls_llm` 에서 확인한다.\n")

    w("## 5. 초기 구현에서 발견한 차이와 수정\n")
    w("| 발견한 차이 | 원인 | 수정 |")
    w("|---|---|---|")
    w("| '가능해'가 들어간 동선 질문이 공지 질문으로 분류됨 | 공지 의도 규칙이 '가능'만 보고 판단 | 분류 규칙에 동선 키워드 우선순위 추가 |")
    w("| 공지 검색이 '영상 촬영 불가' 문장을 놓쳐 충돌을 감지 못함 | 의미 유사도만으로 순위를 매김 | 주제어(영상·촬영) 가산점 |")
    w("| 응답의 로깅 판정 `verdict` 와 공지 판정이 같은 키를 씀 | 응답 필드 이름 충돌 | 공지 판정을 `notice_verdict` 로 분리 |")
    w("| 가까운 구간의 대중교통 '결과 없음'을 Worker 가 재시도 | 예상된 실패와 고칠 수 있는 실패를 구분하지 않음 | `meta.final` 이면 재시도 생략, 조건부 Tool 은 계획 불일치로 보지 않음 |")
    w("| temperature 를 지원하지 않는 모델에서 모든 LLM 호출이 조용히 실패 | 모델별 파라미터 차이 | 거부 응답이면 temperature 를 빼고 다시 요청 |")

    text = "\n".join(out) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"saved → {args.out}")
    bad = [d[0] for d in details if not d[4]]
    if not args.out:
        print(text)
    if bad:
        print("기대와 다른 시나리오:", ", ".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
