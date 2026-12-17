"""C21 (D-044): 보고 탐색 목록 → data/app/reports_list.parquet.

1행 = 보고 1건(R1·R4 적용 후 events.parquet 전부, NAY+PHL). 원문은 정제 파일에 없으므로 data/raw에서
C18과 같은 방법(Description 첫 항목)으로 읽어 앞 300자만 둔다. 제조사명·발생일·원문 전체는 넣지 않는다.
사용: python -m src.reports_list  (data/raw, data/processed 필요)
"""
from __future__ import annotations

import re

import pandas as pd

from src.aggregate import APP, PROCESSED, device_group, event_category
from src.clean_events import dedupe_r1, read_raw
from src.labels_ko import PROBLEM, ko
from src.narratives import narrative_frame, rep_text

OUT = APP / "reports_list.parquet"
MAX_BYTES = 10_000_000  # D-044 크기 상한
CODES = ["NAY", "PHL"]
COLUMNS = ["mdr_report_key", "product_code", "date_received", "year_received", "event_category", "device_group",
           "brand_name", "problems", "summary_report_flag", "text_head"]
ALL = "전체"  # 기기 종류 필터의 '전체'


def joined_problems(problems: pd.DataFrame) -> pd.Series:
    """보고별 문제 유형: 중복 제거·사전순, '; ' 결합."""
    return problems.groupby("mdr_report_key")["problem"].agg(lambda s: "; ".join(sorted(set(s))))


def build(events: pd.DataFrame, problems: pd.DataFrame, texts: pd.DataFrame) -> pd.DataFrame:
    """events: R1·R4 후 보고, problems: (mdr_report_key, problem), texts: (mdr_report_key, text)."""
    df = events.merge(joined_problems(problems).rename("problems"), on="mdr_report_key", how="left",
                      validate="one_to_one")
    df = df.merge(texts[["mdr_report_key", "text"]], on="mdr_report_key", how="left", validate="one_to_one")
    is_nay = df["product_code"] == "NAY"
    out = pd.DataFrame({
        "mdr_report_key": df["mdr_report_key"].astype(str),
        "product_code": df["product_code"],
        "date_received": pd.to_datetime(df["date_received"]).dt.strftime("%Y-%m-%d"),
        "year_received": df["year_received"].astype(int),
        "event_category": df["event_type"].map(event_category),
        "device_group": [device_group(b) if nay else "" for b, nay in zip(df["brand_name"], is_nay)],
        "brand_name": df["brand_name"].fillna(""),
        "problems": df["problems"].fillna(""),
        "summary_report_flag": df["summary_report_flag"].astype(bool),
        "text_head": [rep_text(t) if isinstance(t, str) and t else "" for t in df["text"]],
    })
    assert len(out) == len(events) and out["mdr_report_key"].is_unique
    return out[COLUMNS]


# ---- 보고 탐색 화면의 필터 (views/explore.py) ----

def problem_options(df: pd.DataFrame) -> list[str]:
    """그 코드에 나오는 문제 유형 전부. 한국어 라벨(없으면 원문) 가나다순."""
    values = {p for v in df["problems"] for p in v.split("; ") if p}
    return sorted(values, key=lambda p: (ko(p, PROBLEM).casefold(), p))


def table_key(code: str, years: tuple[int, int], group: str, types: list[str], problem: str | None,
              keyword: str = "") -> str:
    """보고 목록 표의 위젯 key (C27, D-051). 선택은 행 위치라서, 조건이 바뀌면 key도 바꿔 선택을 새로 시작한다.

    key가 같으면 필터 뒤에도 같은 위치가 선택된 채 남아, 고르지 않은 다른 보고의 상세가 보였다.
    """
    key = f"x_table_{code}|{years[0]}-{years[1]}|{group}|{'+'.join(types)}|{problem or ''}"
    return f"{key}|{keyword}" if keyword else key


def filter_reports(df: pd.DataFrame, years: tuple[int, int], group: str, types: list[str],
                   problem: str | None) -> pd.DataFrame:
    m = df["year_received"].between(years[0], years[1]) & df["event_category"].isin(types)
    if group != ALL:
        m &= df["device_group"] == group
    if problem:
        m &= df["problems"].str.contains(rf"(?:^|; ){re.escape(problem)}(?:$|; )", regex=True)
    out = df[m]
    return out.sort_values(["date_received", "mdr_report_key"], ascending=[False, False], kind="mergesort")



def main() -> None:
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    texts = []
    for code in CODES:
        kept, _ = dedupe_r1(read_raw(code))
        texts.append(narrative_frame(kept, set(events.loc[events["product_code"] == code, "mdr_report_key"])))
    out = build(events, problems, pd.concat(texts, ignore_index=True))
    out.to_parquet(OUT, compression="zstd", index=False)
    size = OUT.stat().st_size
    if size > MAX_BYTES:
        OUT.unlink()
        raise SystemExit(f"{OUT.name} {size:,} bytes > {MAX_BYTES:,} (D-044 크기 상한). 파일을 지웠다")
    print("written:", OUT.name, f"{len(out):,} rows", f"{size:,} bytes", flush=True)


if __name__ == "__main__":
    main()
