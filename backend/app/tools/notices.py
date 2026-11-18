"""공지 근거 검색 Tool (F3022). 주최 측 공지·장소 안내를 행사별로 색인한다.

- 벡터 저장소: chromadb (EphemeralClient + 해시 n-gram 임베딩). 사용 불가하면 같은 임베딩의 메모리 색인으로 대체한다.
  (2회차 Vector DB를 이식할 때는 `NoticeIndex`만 교체하면 Tool 입출력은 그대로다.)
- 색인이 없으면 NO_INDEX, 색인은 있는데 답이 없으면 NO_EVIDENCE, 규칙이 충돌하면 verdict='conflict'.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from ..data import seed
from .base import INVALID_INPUT, NO_EVIDENCE, NO_INDEX, ToolSpec, fail, ok, registry

DIM = 1024
MIN_SCORE = 0.12


def embed(text: str) -> list[float]:
    t = re.sub(r"[^0-9A-Za-z가-힣]", "", text)
    grams = Counter(t[i:i + 2] for i in range(len(t) - 1))
    vec = [0.0] * DIM
    for g, n in grams.items():
        vec[hash_g(g) % DIM] += n
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def hash_g(g: str) -> int:  # 프로세스마다 달라지지 않는 해시
    h = 2166136261
    for ch in g:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.다요])\s+", text) if s.strip()]


class NoticeIndex:
    def __init__(self) -> None:
        self.docs: list[dict] = []
        self._chroma = None
        self._col = None

    @property
    def size(self) -> int:
        return len(self.docs)

    def build(self, notices: list[dict]) -> None:
        self.docs = []
        for n in notices:
            for i, s in enumerate(split_sentences(n["text"])):
                self.docs.append({"id": f"{n['id']}-{i}", "text": s, "notice_id": n["id"], "event_id": n["event_id"],
                                  "mission_id": n["mission_id"], "source": n["source"], "date": n["date"],
                                  "address": n.get("address"), "vec": embed(s)})
        self._col = None
        try:  # chromadb 사용 시도
            import chromadb
            from chromadb import EmbeddingFunction

            class _Emb(EmbeddingFunction):
                def __init__(self):  # noqa: D401
                    pass

                def __call__(self, input):  # noqa: A002
                    return [embed(t) for t in input]

                @staticmethod
                def name() -> str:
                    return "duckchive-hash-bigram"

                def get_config(self):
                    return {}

                @staticmethod
                def build_from_config(config):
                    return _Emb()

            self._chroma = chromadb.EphemeralClient()
            try:
                self._chroma.delete_collection("notices")
            except Exception:  # noqa: BLE001
                pass
            col = self._chroma.create_collection("notices", embedding_function=_Emb())
            if self.docs:
                col.add(ids=[d["id"] for d in self.docs], documents=[d["text"] for d in self.docs],
                        metadatas=[{k: (v or "") for k, v in d.items() if k not in ("vec", "text", "id")}
                                   for d in self.docs])
            self._col = col
        except Exception:  # noqa: BLE001
            self._col = None

    def query(self, q: str, event_id: str | None, mission_id: str | None, k: int = 5) -> list[dict]:
        pool = [d for d in self.docs if (not event_id or d["event_id"] == event_id)
                and (not mission_id or d["mission_id"] == mission_id)]
        if not pool:
            return []
        qv = embed(q)
        topics = [t for t in _TOPICS if t in q]   # 질문의 주제어가 들어간 문장에 가산점 (규칙 문장 누락 방지)
        scored = sorted(((_cos(qv, d["vec"]) + (0.25 if any(t in d["text"] for t in topics) else 0.0), d)
                         for d in pool), key=lambda x: -x[0])
        return [{**{k2: v for k2, v in d.items() if k2 != "vec"}, "score": round(s, 3)}
                for s, d in scored[:k] if s >= MIN_SCORE]


index = NoticeIndex()

_NEG = ("불가", "금지", "제한", "안 됩니다", "불허")
_POS = ("가능", "허용", "됩니다")
_TOPICS = ("영상", "사진", "촬영", "삼각대", "동영상", "녹화")


def _polarity(sentence: str) -> str:
    if any(w in sentence for w in _NEG):
        return "deny"
    if any(w in sentence for w in _POS):
        return "allow"
    return "unclear"


def assess(question: str, hits: list[dict]) -> dict:
    """질문의 주제어(영상·사진 등)가 들어간 문장들의 허용/불가를 규칙으로 비교한다. 충돌하면 '확인 필요'."""
    topics = [t for t in _TOPICS if t in question] or []
    rel = [h for h in hits if not topics or any(t in h["text"] for t in topics)]
    pols = {_polarity(h["text"]) for h in rel} - {"unclear"}
    if not pols:
        return {"verdict": "unclear", "latest": None}
    if pols == {"allow", "deny"}:
        latest = max(rel, key=lambda h: h["date"])
        return {"verdict": "conflict", "latest": {"notice_id": latest["notice_id"], "date": latest["date"]}}
    return {"verdict": next(iter(pols)), "latest": None}


def ensure_index() -> None:
    if index.size == 0:
        index.build(seed.NOTICES)


def notice_search(query: str, event_id: str | None = None, mission_id: str | None = None) -> dict:
    if not query or not query.strip():
        return fail(INVALID_INPUT, "검색할 질문이 필요해요.")
    if index.size == 0:
        return fail(NO_INDEX, "이 행사의 공지를 아직 모으지 못했어요.")
    if event_id and not any(d["event_id"] == event_id for d in index.docs):
        return fail(NO_INDEX, "이 행사의 공지를 아직 모으지 못했어요.")
    hits = index.query(query, event_id, mission_id)
    if not hits:
        return fail(NO_EVIDENCE, "공지에서 이 질문의 근거 문장을 찾지 못했어요. 주최 측에 확인이 필요해요.")
    a = assess(query, hits)
    return ok({"evidence": [{"text": h["text"], "source": h["source"], "date": h["date"], "score": h["score"],
                             "notice_id": h["notice_id"], "mission_id": h["mission_id"]} for h in hits],
               "verdict": a["verdict"], "latest": a["latest"]})


registry.register(ToolSpec(
    name="notice_search",
    description="'여기서 영상도 찍어도 돼?'처럼 촬영 허용·특전·운영 시간 등 주최 측 규칙을 물을 때 쓴다. "
                "외부 API로는 알 수 없는 행사별 공지 문장을 근거·출처·공지일과 함께 찾아 준다. "
                "현재 미션이 있으면 mission_id를, 행사를 알면 event_id를 함께 넣는다.",
    parameters={"type": "object", "properties": {
        "query": {"type": "string", "description": "사용자 질문 그대로"},
        "event_id": {"type": "string"}, "mission_id": {"type": "string"}}, "required": ["query"]},
    func=notice_search, kind="local", source="행사 공지 색인(Chroma)", required=["query"]))
