"""C23 (D-042): 공유 링크 — 페이지의 필터 상태를 URL 쿼리(st.query_params)에 담고, 그 URL로 열면 같은 화면.

규칙
- 위젯을 만들기 전에, 그 위젯 키가 세션에 없을 때만 값을 채운다: 쿼리 값이 유효하면 그 값, 아니면 기본값.
  (이미 사용자가 바꾼 값은 덮어쓰지 않는다. 위젯에는 default/value를 따로 주지 않는다 → 중복 설정 경고 없음)
- 잘못된 값(모르는 코드·범위 밖 연도·없는 범주)은 버리고 기본값을 쓴다. 일부만 틀려도 그 항목 전체를 버린다.
- 페이지를 그린 뒤 현재 상태를 쿼리에 다시 쓴다. 기본값과 같은 항목은 빼서 링크를 짧게 둔다.
- 표의 행 선택은 Streamlit이 코드로 정할 수 없어 링크에 담지 않는다.
"""
from __future__ import annotations

from urllib.parse import urlencode

import streamlit as st

SEP = ","


def parse_choice(value: str | None, allowed: list[str]) -> str | None:
    return value if value in allowed else None


def parse_list(value: str | None, allowed: list[str]) -> list[str] | None:
    """쉼표 목록. 모든 항목이 allowed에 있어야 한다. 순서는 allowed 순서로. 빈 문자열 = 빈 목록."""
    if value is None:
        return None
    items = [v for v in value.split(SEP) if v != ""]
    if any(v not in allowed for v in items) or len(set(items)) != len(items):
        return None
    return [a for a in allowed if a in items]


def parse_years(start: str | None, end: str | None, lo: int, hi: int) -> tuple[int, int] | None:
    if start is None and end is None:
        return None
    try:
        a = int(start) if start is not None else lo
        b = int(end) if end is not None else hi
    except ValueError:
        return None
    return (a, b) if lo <= a <= b <= hi else None


def param(name: str) -> str | None:
    return st.query_params.get(name)


def init(key: str, from_query, default) -> None:
    """위젯 키가 세션에 없을 때만 채운다(쿼리 값이 유효하면 그 값, 아니면 기본값)."""
    if key not in st.session_state:
        st.session_state[key] = default if from_query is None else from_query


def encode_list(values: list[str]) -> str:
    return SEP.join(values)


def sync(params: dict[str, str | None]) -> dict[str, str]:
    """현재 상태를 쿼리에 쓴다. None·빈 값은 뺀다. 바뀌었을 때만 써서 불필요한 다시 그리기를 피한다."""
    clean = {k: str(v) for k, v in params.items() if v is not None and v != ""}
    if dict(st.query_params) != clean:
        st.query_params.from_dict(clean)
    return clean


def share_url(params: dict[str, str]) -> str:
    """브라우저의 현재 페이지 주소 + 쿼리. 주소를 모르면(테스트 등) 쿼리만."""
    base = st.context.url or ""
    query = urlencode(params)
    return f"{base}?{query}" if query else base


def show_share(params: dict[str, str], *,
               description: str = "이 주소로 열면 같은 제품코드·필터로 열린다. 표에서 고른 행은 담기지 않는다") -> None:
    """이 화면의 링크(복사 버튼 있는 코드 칸). 접어 둔다."""
    with st.expander("이 화면 링크 (필터 포함)", icon=":material/link:"):
        st.code(share_url(params), language=None, wrap_lines=True)
        st.caption(description)
