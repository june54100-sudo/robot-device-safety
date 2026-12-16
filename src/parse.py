"""형 변환 규칙 (명세 §3.0, S9)."""
from __future__ import annotations

from datetime import date, datetime

FORMATS = {"YYYYMMDD": "%Y%m%d", "YYYY-MM-DD": "%Y-%m-%d"}


def parse_date(value, fmt: str, *, required: bool = False, failures: dict | None = None,
               field: str = "") -> date | None:
    """`fmt` 형식의 문자열을 date로. 실패하면 required면 예외, 아니면 None + failures[field] += 1.

    값이 없을 때(None·빈 문자열)는 결측이며 파싱 실패로 세지 않는다. required면 결측도 예외.
    """
    if value is None or (isinstance(value, str) and value.strip() == ""):
        if required:
            raise ValueError(f"{field or 'date'}: 필수 날짜 결측")
        return None
    try:
        return datetime.strptime(str(value).strip(), FORMATS[fmt]).date()
    except ValueError:
        if required:
            raise ValueError(f"{field or 'date'}: 날짜 파싱 실패 {value!r} (형식 {fmt})") from None
        if failures is not None:
            failures[field] = failures.get(field, 0) + 1
        return None


def to_int(value) -> int | None:
    """빈 문자열·비숫자 → None."""
    if value is None:
        return None
    s = str(value).strip()
    return int(s) if s.isdigit() else None


def to_bool_yn(value) -> bool | None:
    """'Y'/'N' → bool, 그 밖의 값 → None."""
    return {"Y": True, "N": False}.get(str(value).strip().upper()) if value is not None else None


def seq_sort_key(value) -> tuple[int, int]:
    """device_sequence_number 숫자 비교. 비숫자는 맨 뒤."""
    n = to_int(value)
    return (0, n) if n is not None else (1, 0)
