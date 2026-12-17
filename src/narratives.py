"""C18 (D-038): 문제 유형별 원문 문구 묶음 → data/app/nay_narrative_groups.csv.

원문(`mdr_text`)은 정제 파일에 없으므로 data/raw에서 읽는다. R1 대표 레코드만 쓰고, R4를 통과한 NAY 보고만 센다.
사용: python -m src.narratives  (data/raw, data/processed, data/app/nay_top_problems.csv 필요)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import pandas as pd

from src.clean_events import dedupe_r1, read_raw

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
APP = ROOT / "data" / "app"
OUT = APP / "nay_narrative_groups.csv"

NARRATIVE_TYPE = "Description of Event or Problem"
KEY_LEN = 200       # 묶음 키 길이 (D-038)
REP_LEN = 300       # 대표 원문 표시 길이 (D-038)
TOP_GROUPS = 10     # 단위별 행으로 두는 원문 묶음 수 (D-038)
ROW_GROUP, ROW_OTHER, ROW_NONE = "group", "other", "none"
MAUDE_URL = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfmaude/detail.cfm?mdrfoi__id={key}&pc={code}"
COLUMNS = ["problem", "year", "row_type", "group_rank", "n_reports", "n_groups",
           "rep_mdr_report_key", "rep_date_received", "rep_text"]


def first_description(rec: dict) -> str | None:
    """mdr_text 중 Description 항목 가운데 목록에서 처음 나오는 것의 text."""
    for t in rec.get("mdr_text") or []:
        if t.get("text_type_code") == NARRATIVE_TYPE:
            return t.get("text")
    return None


def group_key(text: str | None) -> str:
    """D-038 묶음 키. 빈 문자열이면 '원문 없음'."""
    if not text:
        return ""
    s = re.sub(r"\d+", "0", text.upper())
    s = re.sub(r"[^A-Z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:KEY_LEN]


def rep_text(text: str) -> str:
    return text if len(text) <= REP_LEN else text[:REP_LEN] + "…"


def maude_url(mdr_report_key, code: str = "NAY") -> str:
    return MAUDE_URL.format(key=mdr_report_key, code=code)


def narrative_frame(records: Iterable[dict], keys: set[str]) -> pd.DataFrame:
    """R1 대표 레코드 → (mdr_report_key, text, gkey). keys(R4 통과 보고)에 있는 것만."""
    rows = []
    for rec in records:
        k = rec["mdr_report_key"]
        if k in keys:
            text = first_description(rec)
            rows.append({"mdr_report_key": k, "text": text, "gkey": group_key(text)})
    return pd.DataFrame(rows, columns=["mdr_report_key", "text", "gkey"])


def unit_rows(unit: pd.DataFrame) -> list[dict]:
    """한 단위(보고 집합)의 행: 상위 묶음 ≤ TOP_GROUPS + 기타 묶음 + 원문 없음. unit: gkey, text, date_received, key_num."""
    rows = []
    has_text = unit[unit["gkey"] != ""]
    counts = has_text.groupby("gkey").size().rename("n").reset_index()
    counts = counts.sort_values(["n", "gkey"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    top = counts.head(TOP_GROUPS)
    for i, r in enumerate(top.itertuples(index=False), 1):
        g = has_text[has_text["gkey"] == r.gkey]
        rep = g.sort_values(["date_received", "key_num"], ascending=False, kind="mergesort").iloc[0]
        rows.append({"row_type": ROW_GROUP, "group_rank": i, "n_reports": int(r.n), "n_groups": 1,
                     "rep_mdr_report_key": rep["mdr_report_key"], "rep_date_received": rep["date_received"],
                     "rep_text": rep_text(rep["text"])})
    rest = counts.iloc[TOP_GROUPS:]
    if len(rest):
        rows.append({"row_type": ROW_OTHER, "n_reports": int(rest["n"].sum()), "n_groups": len(rest)})
    n_none = int((unit["gkey"] == "").sum())
    if n_none:
        rows.append({"row_type": ROW_NONE, "n_reports": n_none})
    return rows


def narrative_groups(texts: pd.DataFrame, problems_nay: pd.DataFrame, events_nay: pd.DataFrame,
                     top: pd.DataFrame) -> pd.DataFrame:
    """Top 10 문제(동점 포함)별 (가) 전체 연도, (나) 접수 연도별 묶음 행. 보고 단위로 센다."""
    ev = events_nay[["mdr_report_key", "date_received", "year_received"]]
    base = ev.merge(texts, on="mdr_report_key", how="left", validate="one_to_one")
    if base["gkey"].isna().any():
        raise ValueError(f"원본에 없는 보고 {int(base['gkey'].isna().sum())}건")
    base["key_num"] = base["mdr_report_key"].astype("int64")
    p = problems_nay[problems_nay["problem"].isin(top["problem"])][["mdr_report_key", "problem"]].drop_duplicates()
    joined = p.merge(base, on="mdr_report_key", how="inner")
    if len(joined) != len(p):
        raise ValueError("events에 없는 문제 행")
    out = []
    for problem in top["problem"]:
        sub = joined[joined["problem"] == problem]
        for r in unit_rows(sub):
            out.append({"problem": problem, "year": None, **r})
        for year, ysub in sub.groupby("year_received", sort=True):
            for r in unit_rows(ysub):
                out.append({"problem": problem, "year": int(year), **r})
    df = pd.DataFrame(out, columns=COLUMNS)
    for col in ("year", "group_rank", "n_groups"):
        df[col] = df[col].astype("Int64")
    return df


def main() -> None:
    events = pd.read_parquet(PROCESSED / "events.parquet")
    problems = pd.read_parquet(PROCESSED / "event_problems.parquet")
    ev_nay = events[events["product_code"] == "NAY"]
    pr_nay = problems[problems["product_code"] == "NAY"]
    top = pd.read_csv(APP / "nay_top_problems.csv")
    kept, _ = dedupe_r1(read_raw("NAY"))
    texts = narrative_frame(kept, set(ev_nay["mdr_report_key"]))
    narrative_groups(texts, pr_nay, ev_nay, top).to_csv(OUT, index=False)
    print("written:", OUT.name, OUT.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
