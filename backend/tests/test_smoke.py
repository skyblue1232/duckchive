from app.agents import engine

TODAY = __import__("datetime").date(2026, 11, 18)   # 수요일


def ask(msg, sid="s1", ctx=None, **kw):
    return engine.chat(sid, msg, ctx or {}, today=TODAY, **kw)


def test_graph_nodes():
    g = engine.graph_structure()
    assert {"analyze", "plan", "execute", "judge", "replan", "respond"} <= set(g["nodes"])


def test_smoke_feasible():
    r = ask("이번 토요일 12시부터 움직일 수 있어. 리센느 공연 전에 어디까지 갈 수 있어? 입장 17:30 이야")
    print(r["reply"])
    print(r["conditions"], r["judgement"], r["replans"])
    assert r["intent"] == "plan_before_show"
