"""외부 API 호출 공통 처리. 상태 코드를 Tool 실패 코드로 바꾸고 키가 메시지에 섞이지 않게 한다."""
from __future__ import annotations

import requests

from .base import KEY_INVALID, UPSTREAM_ERROR, fail

TIMEOUT = 8


def request(method: str, url: str, **kw):
    """(response, None) 또는 (None, fail_dict)를 돌려준다."""
    try:
        r = requests.request(method, url, timeout=TIMEOUT, **kw)
    except requests.Timeout:
        return None, fail(UPSTREAM_ERROR, "외부 서비스 응답이 지연되고 있어요. 잠시 후 다시 시도해 주세요.")
    except requests.RequestException:
        return None, fail(UPSTREAM_ERROR, "외부 서비스에 연결하지 못했어요.")
    if r.status_code in (401, 403):
        return None, fail(KEY_INVALID, "외부 API 키가 올바르지 않거나 권한이 없어요. 설정을 확인해 주세요.")
    if r.status_code == 429:
        return None, fail(UPSTREAM_ERROR, "외부 API 호출 한도를 넘었어요. 잠시 후 다시 시도해 주세요.")
    if r.status_code >= 400:
        return None, fail(UPSTREAM_ERROR, f"외부 서비스 오류({r.status_code})")
    return r, None
