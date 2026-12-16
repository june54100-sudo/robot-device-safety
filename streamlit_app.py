"""화면 1개 (PRD §5 기능 A–D + 공통 틀).

data/app/ 의 미리 집계한 파일만 읽고, 실행 중 API는 부르지 않는다.
테스트는 환경 변수 RDS_APP_DIR 로 다른 앱 파일 폴더를 줄 수 있다.
"""
import json
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DEFAULT_APP_DIR = Path(__file__).resolve().parent / "data" / "app"
CODES = ["NAY", "PHL"]
CATEGORIES = ["Malfunction", "Injury", "Death", "Other/Unknown"]

# 고정 문구 원문 (PRD §5)
NOTICE_SAFETY = (
    "안전성 판단 불가 — 이 도구는 FDA에 접수된 보고·리콜 건수만 보여 준다. "
    "보고 수는 발생률이 아니며 보고 관행 변화(예: 2025년 NAY 급증)를 반영할 수 있다."
)
NOTICE_EVENT_TYPE = "event_type은 보고자가 분류한 값이며 기기와의 인과관계를 뜻하지 않는다."
NOTICE_ASR = "2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다."
NOTICE_PHL = (
    "57건은 통계가 아니다. PHL은 요약 보고(VMSR) 대상 코드라 "
    "보고 1건이 여러 사건을 담을 수 있다."
)
NOTICE_CAUSES = "한 리콜이 여러 원인에 들어갈 수 있어 합이 리콜 수보다 클 수 있다"
NO_RECALLS = "해당 없음(리콜 0건)"
LOAD_ERROR = "앱 데이터 파일을 읽지 못해 화면을 그리지 않습니다."

RECALL_COLUMNS = ["event_date_initiated", "root_cause_display", "reason_summary", "recall_status"]


def app_dir() -> Path:
    return Path(os.environ.get("RDS_APP_DIR", DEFAULT_APP_DIR))


def load_data(base: Path) -> dict:
    """앱 파일 6개를 모두 읽는다. 하나라도 없거나 깨지면 예외."""
    read = lambda name: pd.read_csv(base / name, dtype=str, keep_default_na=False)
    return {
        "meta": json.loads((base / "meta.json").read_text(encoding="utf-8")),
        "yearly": read("nay_yearly.csv"),
        "top": read("nay_top_problems.csv"),
        "causes": read("nay_recall_causes.csv"),
        "recalls": read("recalls_table.csv"),
        "phl": read("phl_cases.csv"),
    }


def yearly_totals(yearly: pd.DataFrame) -> pd.DataFrame:
    """연도 합계 n(y)와 부분 연도 여부 (막대 위 숫자)."""
    df = yearly.assign(n_reports=yearly["n_reports"].astype(int))
    out = df.groupby("year", as_index=False).agg(
        n_reports=("n_reports", "sum"), is_partial_year=("is_partial_year", "first")
    )
    return out.sort_values("year", ignore_index=True)


def year_label(year: str, partial: str) -> str:
    return f"{year}*" if partial == "True" else year


def show_header(data: dict, code: str) -> None:
    meta = data["meta"]
    snap = meta["snapshot"]
    fetched = max(v["fetched_at"] for v in snap.values() if v.get("fetched_at"))[:10]
    event_updated = (snap.get(f"event/{code}") or {}).get("last_updated") or "미상"
    recall_updated = (snap.get(f"recall/{code}") or {}).get("last_updated") or "미상"
    total = meta["totals"][code]["after_r1"]
    n_summary = meta["summary_reports"].get(code, 0)

    st.markdown(f"**{NOTICE_SAFETY}**")
    st.markdown(NOTICE_EVENT_TYPE)
    st.caption(
        f"스냅샷 {fetched} 수집 · openFDA 갱신일: 이상사례 {event_updated}, 리콜 {recall_updated}"
    )
    st.caption(f"{code} 보고 {total:,}건 (요약 보고 {n_summary:,}건 포함, 요약 보고도 1건으로 셈)")


def show_yearly(data: dict, snapshot_date: str) -> None:
    st.subheader("A. 연도별 보고 추이 (NAY)")
    yearly = data["yearly"].assign(n_reports=lambda d: d["n_reports"].astype(int))
    yearly["year_label"] = [year_label(y, p) for y, p in zip(yearly["year"], yearly["is_partial_year"])]
    totals = yearly_totals(data["yearly"])
    totals["year_label"] = [year_label(y, p) for y, p in zip(totals["year"], totals["is_partial_year"])]
    order = list(totals["year_label"])

    x = alt.X("year_label:N", sort=order, title="접수 연도 (date_received)")
    bars = (
        alt.Chart(yearly)
        .mark_bar()
        .encode(
            x=x,
            y=alt.Y("sum(n_reports):Q", title="보고 수"),
            color=alt.Color("event_category:N", sort=CATEGORIES, scale=alt.Scale(domain=CATEGORIES),
                            title="event_type"),
            order=alt.Order("cat_order:Q"),
            tooltip=["year", "event_category", "n_reports"],
        )
        .transform_calculate(cat_order=f"indexof({CATEGORIES}, datum.event_category)")
    )
    labels = alt.Chart(totals).mark_text(dy=-6, fontSize=10).encode(
        x=x, y="n_reports:Q", text=alt.Text("n_reports:Q", format=",")
    )
    st.altair_chart(bars + labels, width="stretch")
    partial = totals.loc[totals["is_partial_year"] == "True", "year"]
    if not partial.empty:
        st.caption(f"\\* {partial.iloc[0]}년은 부분 연도(~{snapshot_date})")
    st.caption(NOTICE_ASR)


def show_top_problems(data: dict) -> None:
    st.subheader("B. 문제 유형 Top 10 (NAY)")
    st.dataframe(
        data["top"][["rank", "problem", "n_reports"]],
        hide_index=True,
        column_config={"rank": "순위", "problem": "문제 유형", "n_reports": "보고 수"},
    )


def show_recalls(data: dict, code: str) -> None:
    st.subheader(f"C. 리콜 ({code})")
    if code == "NAY":
        st.markdown("원인별 리콜 이벤트 수")
        st.dataframe(
            data["causes"][["root_cause_description", "n_recall_events"]],
            hide_index=True,
            column_config={"root_cause_description": "원인", "n_recall_events": "리콜 이벤트 수"},
        )
        st.caption(NOTICE_CAUSES)
    rows = data["recalls"][data["recalls"]["product_code"] == code]
    if rows.empty:
        st.markdown(NO_RECALLS)
        return
    st.markdown("리콜 표")
    st.dataframe(
        rows[RECALL_COLUMNS].reset_index(drop=True),
        hide_index=True,
        column_config={
            "event_date_initiated": "개시일",
            "root_cause_display": "원인",
            "reason_summary": "사유 요약",
            "recall_status": "상태",
        },
    )


def show_phl_cases(data: dict) -> None:
    st.subheader("D. PHL 사례 목록")
    st.markdown(f"**{NOTICE_PHL}**")
    st.dataframe(
        data["phl"],
        hide_index=True,
        column_config={
            "date_received": "접수일",
            "brand_name": "브랜드",
            "manufacturer_norm": "제조사",
            "event_type": "event_type",
            "problems": "문제",
            "summary_report_flag": "요약 보고",
        },
    )


def main() -> None:
    st.set_page_config(page_title="로봇 의료기기 보고·리콜 현황", layout="wide")
    try:
        data = load_data(app_dir())
    except Exception:  # 파일 없음·깨짐: 오류 한 줄만, 숫자는 그리지 않는다 (PRD §5 상태 전이)
        st.error(LOAD_ERROR)
        return

    st.title("로봇 의료기기 보고·리콜 현황")
    meta = data["meta"]
    devices = meta.get("devices", {})
    code = st.radio(
        "제품코드",
        CODES,
        index=0,
        horizontal=True,
        key="code",
        format_func=lambda c: f"{c} — {devices[c]['device_name']}" if c in devices else c,
    )
    show_header(data, code)
    snapshot_date = max(v["fetched_at"] for v in meta["snapshot"].values() if v.get("fetched_at"))[:10]

    if code == "NAY":
        show_yearly(data, snapshot_date)
        show_top_problems(data)
        show_recalls(data, code)
    else:
        show_recalls(data, code)
        show_phl_cases(data)

    st.caption(meta["attribution"])


main()
