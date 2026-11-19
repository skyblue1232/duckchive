"""최종 응답 생성 (F3011). 추천(가능한 미션)·보조 정보·판단 기준·근거 Tool 결과를 함께 담고, 제외 사유를 밝힌다.

문장은 계산된 사실만 사용한다. 확인하지 못한 값(대기 시간, 실제 운영 여부)은 단정하지 않는다.
이 도메인(덕질 코스)은 건강·금융처럼 조언이 위험한 도메인이 아니므로 면책 안내는 두지 않되,
사적 공간·실시간 추적·위험한 인증을 미션으로 만들지 않는다는 원칙은 기획서를 따른다.
"""
from __future__ import annotations

from ..domain import courses as course_repo
from ..domain import plans as plan_repo
from . import llm
from .travel_responder import nearby as _nearby, route as _route, trip as _trip
from .memory import memory

SHOW_CARDS = {
    "photo": {"ko": "여기에서 사진을 찍어도 되나요?", "en": "May I take photos here?", "ja": "ここで写真を撮ってもいいですか？",
              "zh": "可以在这里拍照吗？"},
    "video": {"ko": "여기에서 영상을 찍어도 되나요?", "en": "May I record a video here?", "ja": "ここで動画を撮ってもいいですか？",
              "zh": "可以在这里拍视频吗？"},
}


def error_response() -> dict:
    return {"reply": "지금은 요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.", "intent": "error", "error": True,
            "replans": 0, "meta": {}}


def _hm_kor(t: str) -> str:
    return t


def _basis_for(facts: dict, tl: dict | None, cond: dict) -> list[dict]:
    b = []
    if cond.get("entry_time"):
        b.append({"label": "입장 마감", "value": cond["entry_time"], "source": "사용자 입력"})
    if cond.get("start_time"):
        b.append({"label": "출발 가능", "value": cond["start_time"], "source": "사용자 입력"})
    b.append({"label": "사용자 여유", "value": f"{cond.get('margin_min', 10)}분", "source": "사용자 설정"})
    d = facts.get("detail")
    if d:
        so = (d.get("sessions_on_date") or {}).get("times")
        b.append({"label": "공연 회차", "value": (", ".join(so) if so else d.get("sessions_raw") or "-"),
                  "source": "kopis_get_performance_detail", "estimated": bool(facts.get("demo"))})
    if tl:
        if tl.get("final_leg") is not None and d:
            est = "estimate" in tl.get("sources", [])
            b.append({"label": "마지막 장소 → 공연장 도보", "value": f"{tl['final_leg']}분", "source": "tmap_walk_route",
                      "estimated": est})
        for n in tl.get("busy_notes", []):
            b.append({"label": "기존 일정 반영", "value": f"{n['title']} ({n['from']}→{n['to']})", "source": "calendar_list_events"})
    return b


def _proposal(run, s, tl) -> dict:
    course, cond = s["course"], s["cond"]
    d = (s["facts"].get("detail") or {})
    concert = None
    if d:
        concert = {"performance_id": d["id"], "name": d["name"], "venue": (d.get("venue") or {}).get("name"),
                   "entry_time": cond.get("entry_time")}
    return {"course_id": course["id"], "title": course["title"], "visit_date": cond["visit_date"],
            "start_time": tl["timeline"][0]["arrive"] if tl["timeline"] else cond.get("start_time"),
            "end_time": tl["timeline"][-1]["leave"] if tl["timeline"] else None,
            "mission_ids": tl["mission_ids"], "pinned": s.get("pinned", []), "concert": concert,
            "margin_min": cond.get("margin_min", 10), "timeline": tl["timeline"]}


def _tl_view(tl: dict) -> dict:
    return {k: tl[k] for k in ("timeline", "last_finish", "last_departure_limit", "slack_min", "formula",
                               "move_min", "stay_min", "final_leg", "arrive_venue", "feasible")}


def build(run, s) -> dict:
    intent = s.get("intent", "smalltalk")
    cond, facts = s.get("cond", {}), s.get("facts", {})
    base = {"intent": intent, "conditions": cond, "replans": s.get("replans", 0), "feasible": [], "held": [],
            "excluded": s.get("excluded", []), "dropped": s.get("dropped", []), "basis": [], "proposal": None,
            "evidence": [], "needs_clarification": False, "clarification": None, "demo": bool(facts.get("demo")),
            "setup_hint": False, "limit_reached": False, "reply": ""}
    mem = memory.get(run.session_id)
    clar = s.get("clarification") or facts.get("clarification")
    if clar:
        return {**base, "needs_clarification": True, "clarification": clar, "reply": clar["question"]}
    if intent == "smalltalk":
        return {**base, "reply": _smalltalk(run)}
    if intent == "confirm_plan":
        p = mem["proposal"]
        res = plan_repo.create_plan(p["course_id"], p["visit_date"], p["start_time"], p["end_time"], p["mission_ids"],
                                    (p.get("pinned") or [None])[0], p.get("concert"), p.get("margin_min", 10))
        mem["plan_id"] = res["plan"]["id"]
        txt = f"계획을 저장했어요: {p['visit_date']} {p['start_time']}~{p['end_time']}."
        if res["conflicts"]:
            c = res["conflicts"][0]
            txt += f" 같은 날 겹치는 계획이 있어요 ({c['title']} {c['start_time']}~{c['end_time']}). 저장은 했고 일정 조정은 내 계획에서 할 수 있어요."
        return {**base, "reply": txt, "saved_plan": res}
    fn = {"plan_before_show": _plan, "adjust_course": _plan, "check_next_week": _next_week, "notice_qa": _notice,
          "live_replan": _plan, "register_calendar": _register, "route_guide": _route, "nearby": _nearby,
          "trip_suggest": _trip}[intent]
    out = fn(run, s, base)
    errs = facts.get("tool_errors", [])
    if errs:
        out["tool_errors"] = errs
        if any(e["code"] in ("KEY_MISSING", "KEY_INVALID") for e in errs):
            out["setup_hint"] = True
    return out


def _smalltalk(run) -> str:
    t = llm.chat_text("너는 덕질 코스 앱 '덕카이브'의 도우미 토마다. 어떤 질문이든 자유롭게 답하되, 친근한 해요체로 3~5문장 안에서 답해라. "
                      "마크다운 기호(**, #)와 이모지는 쓰지 마라. "
                      "곡 이름·발매일·방송/영상 내용·가게 이름 같은 구체적 사실은 확실하지 않으면 단정하지 말고 '확인이 필요해요'라고 말해라. 지어내지 마라. "
                      "앱에서 도와줄 수 있는 일이 관련 있으면 한 줄로 권해라: 공연 전 코스 가능 여부 계산, 미션 줄이기, 다른 날짜 가능 여부, "
                      "촬영·특전 공지 질문, 현장 대기·소진 시 재계산, 캘린더 등록, 장소 사이 길찾기(도보·대중교통), "
                      "근처 카페·맛집 찾기, 동네 이름으로 하루 코스 짜기.", run.message, run.counter, "smalltalk")
    return t or ("안녕하세요, 토마예요! 이런 걸 도와드릴 수 있어요.\n"
                 "• 공연 전에 어디까지 갈 수 있어?\n• 포토존은 꼭 가고 한 곳만 줄여 줘\n"
                 "• 이 코스 다음 주에도 할 수 있어?\n• 포토존에서 영상도 찍어도 돼?\n• 대기가 30분이래\n"
                 "• 성수 하루 코스 짜줘\n• 해운대 맛집 알려줘\n• 홍대입구역에서 롤링홀까지 어떻게 가?")


def _plan(run, s, base) -> dict:
    j, facts, cond, course = s["judge"], s["facts"], s["cond"], s["course"]
    intent = s["intent"]
    tl = j.get("tl")
    base["basis"] = _basis_for(facts, tl, cond)
    base["notes"] = s.get("notes", [])
    held = [n for n in s.get("notes", []) if n["kind"] == "held"]
    base["held"] = [{"mission_id": n["mission_id"], "title": n["title"], "reason": n["reason"]} for n in held]
    for n in s.get("notes", []):
        if n["kind"] == "alt":
            base["basis"].append({"label": "대체 미션(원본 등록)", "value": n["alt"], "source": "코스 원본"})
    if tl:
        base["criteria"] = {"formula": tl["formula"], "slack_min": tl["slack_min"], "last_departure_limit": tl["last_departure_limit"]}
    sources = (tl or {}).get("sources", [])
    estimated = "estimate" in sources
    est_txt = " 이동 시간은 직선거리로 계산한 예상 시간이라 실제와 조금 다를 수 있어요." if estimated else ""
    concert = (facts.get("detail") or {}).get("name")
    where = f"{concert} " if concert else ""
    st = j["status"]
    if st == "no_session":
        d = facts["detail"]
        times = ", ".join(f"{x['weekday']} {x['time']}" for x in j["sessions"])
        return {**base, "reply": f"{cond.get('visit_date')}에는 {where}회차가 없어요. 확인된 회차는 {times}예요. 방문일을 바꿔서 다시 물어봐 주세요.",
                "judgement": "no_session"}
    if st == "hold":
        und = "; ".join(tl["undetermined"]) if tl and tl["undetermined"] else "이동 시간 조회 실패"
        txt = f"이동 시간을 확인하지 못해서 도착 가능 여부는 판단하지 않았어요. (확인 못한 구간: {und})"
        return {**base, "reply": txt, "judgement": "hold", "feasible": []}
    if st == "none":
        return {**base, "reply": "남은 미션이 없어요. 담아 둔 미션이 모두 끝났거나 제외됐어요.", "judgement": "none"}
    if st in ("limit", "blocked"):
        why = (f"재계획 {s['replans']}번(상한)을 했지만" if st == "limit" else "고정한 미션만 남아 더 줄일 수 없는데")
        txt = (f"{why} {tl['formula']} 안에 들어오지 못해요. 마지막 미션을 마치는 시각 {tl['last_finish']}가 출발 한계 "
               f"{tl['last_departure_limit']}를 {abs(tl['slack_min'])}분 넘겨요. 입장 시각이나 출발 시각, 고정 미션을 조정해 볼까요?")
        return {**base, "reply": txt + est_txt, "judgement": st, "limit_reached": st == "limit",
                "feasible": tl["timeline"], "timeline": _tl_view(tl)}
    # ok
    names = [r["title"] for r in tl["timeline"]]
    proposal = _proposal(run, s, tl)
    mem = memory.get(run.session_id)
    mem["proposal"] = {k: v for k, v in proposal.items() if k != "timeline"}
    parts = []
    if intent == "live_replan":
        parts.append(f"남은 미션 {len(names)}곳을 지금({tl['start']}) 기준으로 다시 짰어요."
                     + (f" 현재 미션 대기 {cond['wait_min']}분은 사용자 제보로 반영했어요." if cond.get("wait_min") else ""))
    elif intent == "adjust_course":
        b = s.get("before")
        parts.append(f"고정 미션({_pin_names(course, s)})은 두고 {len(s['dropped'])}곳을 줄였어요." if s.get("dropped") else "요청대로 코스를 다시 짰어요.")
        if b:
            base["compare"] = {"before": _tl_view(b), "after": _tl_view(tl),
                               "saved_min": (b["move_min"] + b["stay_min"]) - (tl["move_min"] + tl["stay_min"]),
                               "deferred": [d for d in s["dropped"]]}
    else:
        parts.append(f"{where}입장 {tl['entry']} 기준으로 {len(names)}곳을 돌 수 있어요." if not s.get("dropped")
                     else f"처음 코스는 시간이 모자라 {s['replans']}번 다시 짜서 {len(names)}곳으로 줄였어요.")
    parts.append(f"마지막 곳은 {tl['last_departure_limit']}까지 나오면 돼요 ({tl['formula']}).")
    parts.append(f"대기 시간은 알 수 없어서 '{tl['last_departure_limit']}까지 나올 수 있을 때' 가능해요.")
    if tl.get("busy_notes"):
        n = tl["busy_notes"][0]
        parts.append(f"기존 일정 '{n['title']}'을(를) 반영해 시각을 조정했어요.")
    if s.get("dropped"):
        parts.append("빠진 곳: " + ", ".join(d["title"] for d in s["dropped"]) + " (원본 코스에 남아 있고 도감에 보관할 수 있어요).")
    if s.get("excluded"):
        parts.append("제외: " + ", ".join(f"{e['title']}({e['reason']})" for e in s["excluded"]) + ".")
    for n in base["held"]:
        parts.append(f"{n['title']}: {n['reason']}")
    for n in s.get("notes", []):
        if n["kind"] == "alt":
            parts.append(f"특전이 소진돼서 원본에 등록된 대체 미션 '{n['alt']}'으로 바꿨어요.")
    unver = [m for m in course["missions"] if m["id"] in s["active_ids"] and facts.get("places") and not facts["places"].get(m["id"], {}).get("verified", True)]
    if unver:
        parts.append("주소로 확인하지 못한 장소가 있어 행사 연결은 공지 기준으로만 믿어요: " + ", ".join(m["place_name"] for m in unver) + ".")
    return {**base, "reply": " ".join(parts) + est_txt, "judgement": "ok", "feasible": tl["timeline"],
            "timeline": _tl_view(tl), "proposal": proposal}


def _pin_names(course, s) -> str:
    ms = {m["id"]: m["title"] for m in course["missions"]}
    return ", ".join(ms[i] for i in s.get("pinned", []) if i in ms) or "없음"


def _notice(run, s, base) -> dict:
    r = s["facts"].get("notice")
    mid = s["facts"].get("notice_mission")
    if not r or not r["ok"]:
        code = (r or {}).get("error", {}).get("code", "NO_RESULT")
        msg = {"NO_INDEX": "이 행사의 공지를 아직 모으지 못했어요. 주최 측 공지를 직접 확인해 주세요.",
               "NO_EVIDENCE": "공지 문서에서 이 질문의 근거를 찾지 못했어요. 확인되지 않은 내용은 말씀드릴 수 없어서, 주최 측에 확인이 필요해요."}.get(
            code, (r or {}).get("error", {}).get("message", "공지를 확인하지 못했어요."))
        return {**base, "reply": msg, "judgement": code.lower(), "basis": [{"label": "공지 확인", "value": {"NO_INDEX": "모은 공지 없음", "NO_EVIDENCE": "관련 문장 없음"}.get(code, "확인 못 함"), "source": "notice_search"}]}
    d = r["data"]
    ev_ = d["evidence"][:3]
    v = d["verdict"]
    top = ev_[0]
    sc = SHOW_CARDS["video"] if "영상" in run.message else SHOW_CARDS["photo"]
    if v == "conflict":
        lt = d["latest"]
        txt = (f"공지가 서로 달라서 '확인 필요'예요. 가장 최근 공지({lt['date']})를 먼저 보되 현장 안내를 꼭 확인해 주세요.\n"
               + "\n".join(f"• {e['text']} ({e['source']}, {e['date']})" for e in ev_))
    elif v == "allow":
        txt = f"공지상 가능해요. 근거: “{top['text']}” ({top['source']}, {top['date']})"
    elif v == "deny":
        txt = f"공지상 안 돼요. 근거: “{top['text']}” ({top['source']}, {top['date']})"
    else:
        txt = f"공지에 직접 답은 없지만 관련 문장을 찾았어요: “{top['text']}” ({top['source']}, {top['date']}). 확인이 필요해요."
    return {**base, "reply": txt, "evidence": ev_, "notice_verdict": v, "judgement": v, "show_card": sc,
            "basis": [{"label": "근거 공지", "value": e["source"] + " · " + e["date"], "source": "notice_search"} for e in ev_]}


def _next_week(run, s, base) -> dict:
    course, cond, facts = s["course"], s["cond"], s["facts"]
    vd, period = cond["visit_date"], course.get("event_period")
    ok_, ex, recheck = [], [], []
    for m in course["missions"]:
        if m.get("event_bound"):
            if period and not (period["start"] <= vd <= period["end"]):
                ex.append({"mission_id": m["id"], "title": m["title"],
                           "reason": f"행사 기간({period['start']}~{period['end']})이 지났어요"})
            else:
                ok_.append({"mission_id": m["id"], "title": m["title"], "note": "행사 기간 안이에요"})
        else:
            r = facts.get("notice_by_mission", {}).get(m["id"])
            note = "상시 공개 장소예요. 방문 조건(운영 시간)을 다시 확인하세요"
            if r and r["ok"]:
                e = r["data"]["evidence"][0]
                note += f": “{e['text']}” ({e['source']}, {e['date']})"
            else:
                note += " (공식 공지가 없어 운영 여부는 ‘확인 필요’)"
            recheck.append({"mission_id": m["id"], "title": m["title"], "note": note})
    parts = [f"{vd} 기준으로 다시 봤어요."]
    if ex:
        parts.append("제외: " + ", ".join(f"{e['title']}({e['reason']})" for e in ex) + ".")
    if ok_:
        parts.append("가능: " + ", ".join(o["title"] for o in ok_) + ".")
    if recheck:
        parts.append("확인 필요: " + "; ".join(f"{r['title']} — {r['note']}" for r in recheck))
    if ex:
        parts.append("대체 후보가 등록돼 있지 않아서, 남은(제외된) 미션은 도감에 보관해 둘 수 있어요.")
    return {**base, "reply": " ".join(parts), "excluded": ex, "feasible": ok_, "held": recheck, "judgement": "checked",
            "basis": [{"label": "행사 기간", "value": f"{period['start']}~{period['end']}" if period else "정보 없음",
                       "source": "코스 원본(주최 공지)"}, {"label": "새 방문일", "value": vd, "source": "사용자 입력"}],
            "keep_in_dex": [e["mission_id"] for e in ex]}


def _register(run, s, base) -> dict:
    r = s["facts"].get("registered")
    if r and r["ok"]:
        e = r["data"]["event"]
        return {**base, "reply": f"캘린더에 등록했어요: {e['title']} ({e['date']} {e['start_time']}~{e['end_time']}).",
                "judgement": "registered", "calendar_event": e}
    err = (r or {}).get("error", {"message": "등록하지 못했어요."})
    unavailable = err.get("code") == "KEY_MISSING"
    msg = "지금은 캘린더에 연결할 수 없어요. 잠시 후 다시 시도해 주세요." if unavailable else err["message"]
    return {**base, "reply": msg, "judgement": "failed", "setup_hint": unavailable}

