"""화면 1개 (PRD §5 기능 A–D + 공통 틀).

data/app/ 의 미리 집계한 파일만 읽고, 실행 중 API는 부르지 않는다.
테스트는 환경 변수 RDS_APP_DIR 로 다른 앱 파일 폴더를 줄 수 있다.
"""
import json
import os
from functools import partial
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.labels_ko import (ATTRIBUTION_KO, DEVICE_NAME, EVENT_TYPE, PROBLEM, RECALL_STATUS, ROOT_CAUSE, YES_NO,
                           ko, ko_joined)
from src.narratives import ROW_GROUP, ROW_NONE, ROW_OTHER, maude_url
from src.report_xlsx import MIME, build_report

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
REPORT_NOTICES = [NOTICE_SAFETY, NOTICE_EVENT_TYPE, NOTICE_ASR, NOTICE_PHL]  # 리포트 안내 시트 (D-037)
NOTICE_CAUSES = "한 리콜이 여러 원인에 들어갈 수 있어 합이 리콜 수보다 클 수 있다"
NO_RECALLS = "해당 없음(리콜 0건)"
PROBLEM_YEAR_TITLE = "문제 유형 × 접수 연도 (NAY)"
PROBLEM_YEAR_CAPTION = "위 문제 유형 Top 10을 접수 연도(date_received)별로 나눈 보고 수. 칸 색이 진할수록 보고 수가 많다(색은 로그 척도)"
NARR_CAPTION = ("설명 원문(Description of Event or Problem) 앞 200자를 정규화한 문구가 같은 보고끼리 묶었다(D-038). "
                "대표 원문은 묶음에서 가장 최근에 접수된 보고의 앞 300자로, 보고자가 쓴 영어 그대로다(번역·요약 없음). "
                "같은 묶음이라도 같은 사건이나 같은 원인을 뜻하지 않는다")
LAG_TITLE = "사건 발생 → FDA 접수 기간 (NAY)"
LAG_CAPTION = ("사건 발생일(date_of_event)부터 FDA 접수일(date_received)까지 걸린 날짜 구간별 보고 수. "
               "발생일은 보고자가 적은 값이며 제조사가 사건을 안 날과 다를 수 있다")
DEVICE_TITLE = "기기 종류별 보고 수 (NAY)"
DEVICE_CAPTION = "보고서의 브랜드명(brand_name)을 규칙으로 묶은 보고 수. 순서는 규칙에서 정한 고정 순서"
TIMELINE_TITLE = "리콜 개시 연도별 이벤트 수 (NAY)"
TIMELINE_CAPTION = "리콜 개시일(event_date_initiated) 연도별 고유 리콜 이벤트 수. 막대는 현재 상태별 누적, 막대 위 숫자는 연도 합계"
RECALL_STATUSES = ["Open, Classified", "Terminated", "Completed"]
# dataviz 검증기(light, all pairs) 실패 0. #f2a600은 흰 바탕 대비 3:1 미만 경고 → 범례·툴팁·연도 합계로 보완
STATUS_COLORS = ["#257de0", "#008a17", "#f2a600"]
EMPTY_CATEGORIES = "event_type을 하나 이상 고르면 차트가 보입니다."
LOAD_ERROR = "앱 데이터 파일을 읽지 못해 화면을 그리지 않습니다."

# 차트 범주 색: 1–3은 dataviz 기본 범주 팔레트 1·2·7번(명도대·CVD ΔE 26.6·일반 ΔE 35.2 검증 통과),
# Other/Unknown은 맥락용 회색. 범주 순서 고정(누적 순서 = CATEGORIES).
CATEGORY_COLORS = ["#257de0", "#f47230", "#6a4ce2", "#b8bec6"]
SUBTITLE = "FDA openFDA의 이상사례(MAUDE) 보고와 리콜을 제품코드별로 모아 본 화면"

# 다른 데이터 앱(Our World in Data 차트 카드, GOV.UK 경고 박스, Datawrapper 표)을 참고한 최소 스타일.
# st.html 은 <style>만 있으면 화면 공간을 차지하지 않는다.
CSS = """
<style>
.block-container {max-width: 1180px; padding-top: 2.2rem;}
h1 {font-weight: 750; letter-spacing: -0.02em;}
h3 {font-size: 1.12rem !important; font-weight: 700;}
.rds-notice {border-left: 4px solid #e0a100; background: #fff8e6; border-radius: 6px;
  padding: 0.85rem 1rem; margin: 0.4rem 0 0.2rem; line-height: 1.6; color: #3b3320;}
.rds-notice strong {display: block; margin-bottom: 0.25rem; color: #2b2410;}
.rds-notice .rds-sub {font-size: 0.92rem; color: #5c5238;}
.rds-meta {color: #5f6670; font-size: 0.88rem; line-height: 1.7; margin-bottom: 0.6rem;}
.rds-phl {border-left: 4px solid #6a4ce2; background: #f4f1fe; border-radius: 6px;
  padding: 0.7rem 1rem; margin-bottom: 0.6rem; line-height: 1.6;}
[class*="st-key-card_"] {background: #ffffff; box-shadow: 0 1px 2px rgba(16, 24, 40, 0.05); padding: 1.1rem 1.25rem;}
[class*="st-key-card_"] h3 {padding-top: 0.2rem;}
</style>
"""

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
        "problem_year": read("nay_problem_year.csv"),
        "event_lag": read("nay_event_lag.csv"),
        "device_groups": read("nay_device_groups.csv"),
        "recall_timeline": read("nay_recall_timeline.csv"),
        "narratives": read("nay_narrative_groups.csv"),
        "group_yearly": read("nay_group_yearly.csv"),
        "group_top": read("nay_group_top_problems.csv"),
        "group_problem_year": read("nay_group_problem_year.csv"),
        "group_event_lag": read("nay_group_event_lag.csv"),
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


REPORT_ROUTE_ENV = "RDS_REPORT_ROUTE"  # app.py(ASGI)가 1로 설정 (D-043)
REPORT_PATH = "/report.xlsx"
REPORT_HELP = "NAY·PHL 전 구역 표 + 규칙 + 고정 문구·출처. 한국어 열은 참고 번역, 원문 열 포함"


def report_filename(snapshot: str) -> str:
    return f"robot-device-safety_{snapshot}.xlsx"


def snapshot_date(meta: dict) -> str:
    return max(v["fetched_at"] for v in meta["snapshot"].values() if v.get("fetched_at"))[:10]


# C16 (D-036): 구역 번호는 화면에 그려지는 순서대로 1부터 매긴다. PRD 기능 A–D 문자는 화면에 쓰지 않는다.
_section_no = [0]
# C19 (D-040): 선택한 기기 종류와 그 보고 수. None이면 '전체'(기존 파일 그대로)
_group: list[tuple[str, int] | None] = [None]
ALL_GROUPS = "전체"
GROUP_FILES = {"yearly": "group_yearly", "top": "group_top", "problem_year": "group_problem_year",
               "event_lag": "group_event_lag"}
NARR_GROUP_NOTE = "원문 묶음은 기기 종류 '전체'에서만 볼 수 있다(묶음 파일이 전체 기준, D-040)"


def heading(title: str, scope: str | None = None) -> None:
    """scope: 'group' = 기기 종류 필터로 재집계한 구역, 'all' = 필터와 무관한 구역 (D-040)."""
    _section_no[0] += 1
    st.subheader(f"{_section_no[0]}. {title}")
    if _group[0] and scope == "group":
        name, n = _group[0]
        st.caption(f"기기 종류: **{name}** 보고 {n:,}건만 집계 (기기 종류 필터, D-040)")
    elif _group[0] and scope == "all":
        st.caption("기기 종류 필터와 무관 (전체 기준)")


def group_view(data: dict, group: str) -> dict:
    """D-040: 재집계 구역 4개의 데이터만 선택 그룹 행으로 바꾼다. 열은 기존 파일과 같다."""
    view = dict(data)
    for key, gkey in GROUP_FILES.items():
        df = data[gkey]
        view[key] = df[df["device_group"] == group].drop(columns="device_group").reset_index(drop=True)
    return view


def show_header(data: dict, code: str) -> None:
    meta = data["meta"]
    snap = meta["snapshot"]
    event_updated = (snap.get(f"event/{code}") or {}).get("last_updated") or "미상"
    recall_updated = (snap.get(f"recall/{code}") or {}).get("last_updated") or "미상"
    total = meta["totals"][code]["after_r1"]
    n_summary = meta["summary_reports"].get(code, 0)

    st.markdown(
        f'<div class="rds-notice"><strong>⚠ {NOTICE_SAFETY}</strong>'
        f'<span class="rds-sub">{NOTICE_EVENT_TYPE}</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="rds-meta">스냅샷 {snapshot_date(meta)} 수집 · openFDA 갱신일: '
        f"이상사례 {event_updated}, 리콜 {recall_updated}<br>"
        f"{code} 보고 {total:,}건 (요약 보고 {n_summary:,}건 포함, 요약 보고도 1건으로 셈)</div>",
        unsafe_allow_html=True,
    )


def show_yearly(data: dict, snapshot: str) -> None:
    heading("연도별 보고 추이 (NAY)", "group")
    # C10 (D-027): 범주를 골라 보면 Malfunction에 묻힌 Injury·Death 규모가 보인다. 기본은 4범주 전부(값 불변).
    picked = st.pills("보여 줄 보고 유형(event_type)", CATEGORIES, selection_mode="multi", default=CATEGORIES,
                      key="event_types", format_func=lambda c: ko(c, EVENT_TYPE))
    cats = [c for c in CATEGORIES if c in (picked or [])]
    if not cats:
        st.info(EMPTY_CATEGORIES)
        st.caption(NOTICE_ASR)  # 고정 문구는 선택과 무관하게 남긴다
        return
    if len(cats) == len(CATEGORIES):
        st.caption("접수 연도(date_received)별 보고 수. 막대는 보고 유형(event_type)별 누적, 막대 위 숫자는 연도 합계")
    else:
        st.caption(f"접수 연도(date_received)별 보고 수. 선택한 event_type"
                   f"({', '.join(ko(c, EVENT_TYPE) for c in cats)})만 보이며, 막대 위 숫자는 선택한 범주의 연도 합계")
    selected = data["yearly"][data["yearly"]["event_category"].isin(cats)]
    yearly = selected.assign(n_reports=lambda d: d["n_reports"].astype(int),
                             event_label=lambda d: [ko(c, EVENT_TYPE) for c in d["event_category"]])
    labels_all = [ko(c, EVENT_TYPE) for c in CATEGORIES]
    yearly["year_label"] = [year_label(y, p) for y, p in zip(yearly["year"], yearly["is_partial_year"])]
    totals = yearly_totals(selected)
    totals["year_label"] = [year_label(y, p) for y, p in zip(totals["year"], totals["is_partial_year"])]
    order = list(totals["year_label"])

    x = alt.X("year_label:N", sort=order, title=None,
              axis=alt.Axis(labelAngle=0, ticks=False, domainColor="#c9ced6"))
    bars = (
        alt.Chart(yearly)
        .mark_bar(stroke="#ffffff", strokeWidth=1, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=x,
            y=alt.Y("sum(n_reports):Q", title=None,
                    axis=alt.Axis(format="~s", gridColor="#eceff3", domain=False, ticks=False)),
            color=alt.Color("event_label:N", sort=labels_all,
                            scale=alt.Scale(domain=labels_all, range=CATEGORY_COLORS),
                            legend=alt.Legend(title="보고 유형", orient="top", direction="horizontal",
                                              values=[ko(c, EVENT_TYPE) for c in cats])),
            order=alt.Order("cat_order:Q"),
            tooltip=[alt.Tooltip("year", title="연도"), alt.Tooltip("event_label", title="보고 유형"),
                     alt.Tooltip("n_reports", title="보고 수", format=",")],
        )
        .transform_calculate(cat_order=f"indexof({CATEGORIES}, datum.event_category)")
    )
    labels = alt.Chart(totals).mark_text(dy=-7, fontSize=11, color="#3d434b").encode(
        x=x, y="n_reports:Q", text=alt.Text("n_reports:Q", format=",")
    )
    chart = (bars + labels).properties(height=380).configure(background="#ffffff").configure_view(stroke=None).configure_axis(
        labelColor="#5f6670", titleColor="#5f6670", labelFontSize=11, titleFontSize=12, titleFontWeight="normal"
    ).configure_legend(labelColor="#3d434b", titleColor="#5f6670", symbolType="square")
    st.altair_chart(chart, width="stretch")
    partial = totals.loc[totals["is_partial_year"] == "True", "year"]
    if not partial.empty:
        st.caption(f"\\* {partial.iloc[0]}년은 부분 연도(~{snapshot})")
    st.caption(NOTICE_ASR)


def count_column(label: str, values: pd.Series) -> st.column_config.ProgressColumn:
    """표 안 막대(Datawrapper 표 방식). 모든 행을 같은 방식으로 그린다."""
    return st.column_config.ProgressColumn(
        label, format="localized", min_value=0, max_value=int(values.max()), color="#257de0", width=175
    )


def show_top_problems(data: dict) -> tuple[int, str | None]:
    heading("문제 유형 Top 10 (NAY)", "group")
    top = data["top"][["rank", "problem", "n_reports"]].assign(n_reports=lambda d: d["n_reports"].astype(int))
    top.insert(1, "problem_ko", [ko(p, PROBLEM) for p in top["problem"]])
    st.dataframe(
        top,
        hide_index=True,
        width="stretch",
        column_config={
            "rank": st.column_config.TextColumn("순위", width=48),
            "problem_ko": st.column_config.TextColumn("문제 유형", width=190),
            "problem": st.column_config.TextColumn("원문", width=150),
            "n_reports": count_column("보고 수", top["n_reports"]),
        },
    )
    if _group[0]:
        st.caption(NARR_GROUP_NOTE)
        return _section_no[0], None
    picked = st.selectbox("원문 묶음 보기", list(top["problem"]), index=None, key="narr_top",
                          format_func=lambda p: ko(p, PROBLEM), placeholder="문제 유형 선택")
    return _section_no[0], picked  # 묶음 표는 반쪽 폭에서 원문이 잘려 main에서 전체 폭 카드로 그린다


def narrative_table(groups: pd.DataFrame, problem: str, year: str | None) -> pd.DataFrame:
    """C18 (D-038): 한 칸(문제 유형 × 전체 연도 또는 접수 연도)의 묶음 행. 행 합 = 그 칸 보고 수."""
    g = groups[(groups["problem"] == problem) & (groups["year"] == (year or ""))]
    label = {ROW_OTHER: lambda r: f"기타 ({int(r['n_groups']):,}개 묶음)", ROW_NONE: lambda r: "원문 없음",
             ROW_GROUP: lambda r: r["group_rank"]}
    return pd.DataFrame({
        "group": [label[r["row_type"]](r) for _, r in g.iterrows()],
        "n_reports": g["n_reports"].astype(int).to_numpy(),
        "rep_text": g["rep_text"].to_numpy(),
        "rep_date_received": g["rep_date_received"].to_numpy(),
        "maude": [maude_url(k) if k else "" for k in g["rep_mdr_report_key"]],
    })


def show_narratives(data: dict, problem: str, year: str | None, key: str) -> None:
    df = narrative_table(data["narratives"], problem, year)
    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        height=(len(df) + 1) * 35 + 3,  # 기타·원문 없음 행까지 스크롤 없이 보이게(최대 12행)
        key=key,
        column_config={
            "group": st.column_config.TextColumn("묶음", width=150),
            "n_reports": count_column("보고 수", df["n_reports"]),
            "rep_text": st.column_config.TextColumn("대표 원문 (영어, 앞 300자)", width="large"),
            "rep_date_received": st.column_config.TextColumn("대표 보고 접수일", width=100),
            "maude": st.column_config.LinkColumn("MAUDE", display_text="원문 보기", width=80),
        },
    )
    where = f"{ko(problem, PROBLEM)} · {year + '년' if year else '전체 연도'}"
    st.caption(f"{where} 보고 {int(df['n_reports'].sum()):,}건. {NARR_CAPTION}")


def show_problem_year(data: dict, snapshot: str) -> None:
    """C11 (D-027): 문제 유형 Top 10을 접수 연도별로 편다. 모든 칸이 같은 색 척도(강조 없음)."""
    heading(PROBLEM_YEAR_TITLE, "group")
    st.caption(PROBLEM_YEAR_CAPTION)
    df = data["problem_year"].assign(n_reports=lambda d: d["n_reports"].astype(int),
                                     rank=lambda d: d["rank"].astype(int))
    df["year_label"] = [year_label(y, p) for y, p in zip(df["year"], df["is_partial_year"])]
    years = list(dict.fromkeys(df.sort_values("year")["year_label"]))
    df["problem_ko"] = [ko(p, PROBLEM) for p in df["problem"]]
    problems = list(dict.fromkeys(df.sort_values(["rank", "problem"])["problem_ko"]))
    chart = (
        alt.Chart(df)
        .mark_rect(stroke="#ffffff", strokeWidth=1)
        .encode(
            x=alt.X("year_label:N", sort=years, title=None,
                    axis=alt.Axis(labelAngle=0, ticks=False, domain=False, labelFontSize=10)),
            y=alt.Y("problem_ko:N", sort=problems, title=None,
                    axis=alt.Axis(ticks=False, domain=False, labelLimit=230)),
            color=alt.Color("n_reports:Q", scale=alt.Scale(type="symlog", range=["#eef4fc", "#0b4f9c"]),
                            legend=alt.Legend(title="보고 수", format="~s", orient="right")),
            tooltip=[alt.Tooltip("problem_ko", title="문제 유형"), alt.Tooltip("problem", title="원문"),
                     alt.Tooltip("year", title="연도"),
                     alt.Tooltip("n_reports", title="보고 수", format=",")],
        )
        .properties(height=320)
        .configure(background="#ffffff")
        .configure_view(stroke=None)
        .configure_axis(labelColor="#3d434b", labelFontSize=11)
        .configure_legend(labelColor="#3d434b", titleColor="#5f6670", titleFontWeight="normal")
    )
    st.altair_chart(chart, width="stretch")
    partial = df.loc[df["is_partial_year"] == "True", "year"]
    if not partial.empty:
        st.caption(f"\\* {partial.iloc[0]}년은 부분 연도(~{snapshot})")
    if _group[0]:
        st.caption(NARR_GROUP_NOTE)
        return
    p_col, y_col = st.columns(2)
    picked = p_col.selectbox("원문 묶음 보기: 문제 유형", list(dict.fromkeys(df.sort_values(["rank", "problem"])["problem"])),
                             index=None, key="narr_py_problem", format_func=lambda p: ko(p, PROBLEM),
                             placeholder="문제 유형 선택")
    cells = df[(df["problem"] == picked) & (df["n_reports"] > 0)].sort_values("year")
    labels = dict(zip(cells["year"], cells["year_label"]))
    year = y_col.selectbox("연도", list(labels), index=None, key="narr_py_year", format_func=labels.get,
                           placeholder="연도 선택", disabled=picked is None)
    if picked and year:
        show_narratives(data, picked, year, key="narr_py_table")


def show_event_lag(data: dict) -> None:
    """C12 (D-029): 발생일→접수일 기간 구간별 보고 수. 고정 순서, 발생일 없음은 회색."""
    heading(LAG_TITLE, "group")
    st.caption(LAG_CAPTION)
    df = data["event_lag"].assign(n_reports=lambda d: d["n_reports"].astype(int),
                                  bucket_order=lambda d: d["bucket_order"].astype(int))
    order = list(df.sort_values("bucket_order")["bucket"])
    missing = order[-1]
    df["kind"] = ["missing" if b == missing else "lag" for b in df["bucket"]]
    y = alt.Y("bucket:N", sort=order, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=220))
    bars = alt.Chart(df).mark_bar(cornerRadiusTopRight=2, cornerRadiusBottomRight=2).encode(
        y=y,
        x=alt.X("n_reports:Q", title=None,
                axis=alt.Axis(format="~s", gridColor="#eceff3", domain=False, ticks=False)),
        color=alt.Color("kind:N", scale=alt.Scale(domain=["lag", "missing"], range=["#257de0", "#b8bec6"]),
                        legend=None),
        tooltip=[alt.Tooltip("bucket", title="기간"), alt.Tooltip("n_reports", title="보고 수", format=",")],
    )
    labels = alt.Chart(df).mark_text(align="left", dx=4, fontSize=11, color="#3d434b").encode(
        y=y, x="n_reports:Q", text=alt.Text("n_reports:Q", format=",")
    )
    chart = (bars + labels).properties(height=300).configure(background="#ffffff").configure_view(
        stroke=None).configure_axis(labelColor="#3d434b", labelFontSize=11)
    st.altair_chart(chart, width="stretch")
    n_missing = int(df.loc[df["bucket"] == missing, "n_reports"].iloc[0])
    st.caption(f"발생일 없음 {n_missing:,}건. 731일 이상에는 발생일 입력 오류로 보이는 값도 그대로 들어 있다(D-029)")


def show_device_groups(data: dict) -> None:
    """C13 (D-030): 브랜드명 묶기 규칙에 따른 기기 종류별 보고 수. 표시 순서 고정(순위 강조 없음)."""
    heading(DEVICE_TITLE, "all")
    st.caption(DEVICE_CAPTION)
    df = data["device_groups"][["device_group", "n_reports", "n_raw_brands"]].assign(
        n_reports=lambda d: d["n_reports"].astype(int), n_raw_brands=lambda d: d["n_raw_brands"].astype(int))
    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        height=423,
        column_config={
            "device_group": st.column_config.TextColumn("기기 종류", width=170),
            "n_reports": count_column("보고 수", df["n_reports"]),
            "n_raw_brands": st.column_config.NumberColumn("원 브랜드명 수", width=95, format="localized"),
        },
    )
    n_unclassified = int(df.loc[df["device_group"] == "미분류", "n_reports"].iloc[0])
    st.caption(f"미분류 {n_unclassified:,}건 · 묶기 규칙 D-030(브랜드명 글자로만 판단, 결과를 보고 규칙을 고치지 않음)")


def show_recall_timeline(data: dict) -> None:
    """C14 (D-027): 리콜 개시 연도 × 상태별 고유 리콜 이벤트 수(R5). NAY 전용."""
    heading(TIMELINE_TITLE, "all")
    st.caption(TIMELINE_CAPTION)
    df = data["recall_timeline"].assign(n_recall_events=lambda d: d["n_recall_events"].astype(int),
                                        status_ko=lambda d: [ko(s, RECALL_STATUS) for s in d["recall_status"]])
    statuses_ko = [ko(s, RECALL_STATUS) for s in RECALL_STATUSES]
    df["year_label"] = [year_label(y, p) for y, p in zip(df["year"], df["is_partial_year"])]
    totals = df.groupby(["year", "year_label"], as_index=False)["n_recall_events"].sum()
    order = list(dict.fromkeys(df.sort_values("year")["year_label"]))
    x = alt.X("year_label:N", sort=order, title=None,
              axis=alt.Axis(labelAngle=0, ticks=False, domainColor="#c9ced6"))
    bars = (
        alt.Chart(df)
        .mark_bar(stroke="#ffffff", strokeWidth=1)
        .encode(
            x=x,
            y=alt.Y("sum(n_recall_events):Q", title=None,
                    axis=alt.Axis(tickMinStep=1, gridColor="#eceff3", domain=False, ticks=False)),
            color=alt.Color("status_ko:N", sort=statuses_ko,
                            scale=alt.Scale(domain=statuses_ko, range=STATUS_COLORS),
                            legend=alt.Legend(title="상태", orient="top", direction="horizontal")),
            order=alt.Order("status_order:Q"),
            tooltip=[alt.Tooltip("year", title="개시 연도"), alt.Tooltip("status_ko", title="상태"),
                     alt.Tooltip("n_recall_events", title="리콜 이벤트 수")],
        )
        .transform_calculate(status_order=f"indexof({RECALL_STATUSES}, datum.recall_status)")
    )
    labels = alt.Chart(totals).mark_text(dy=-7, fontSize=11, color="#3d434b").encode(
        x=x, y="n_recall_events:Q", text="n_recall_events:Q"
    )
    chart = (bars + labels).properties(height=260).configure(background="#ffffff").configure_view(
        stroke=None).configure_axis(labelColor="#5f6670", labelFontSize=11).configure_legend(
        labelColor="#3d434b", titleColor="#5f6670", symbolType="square", titleFontWeight="normal")
    st.altair_chart(chart, width="stretch")
    notes = []
    partial = df.loc[df["is_partial_year"] == "True", "year"]
    if not partial.empty:
        updated = (data["meta"]["snapshot"].get("recall/NAY") or {}).get("last_updated") or "미상"
        notes.append(f"\\* {partial.iloc[0]}년은 부분 연도(리콜 갱신일 {updated})")
    nay = data["recalls"][data["recalls"]["product_code"] == "NAY"]
    n_no_date = int((nay["event_date_initiated"] == "").sum())
    notes.append(f"개시일 없음 {n_no_date:,}건")
    st.caption(" · ".join(notes))


def show_recall_causes(data: dict) -> None:
    heading("리콜 원인 (NAY)", "all")
    st.markdown("원인별 리콜 이벤트 수")
    causes = data["causes"][["root_cause_description", "n_recall_events"]].assign(
        n_recall_events=lambda d: d["n_recall_events"].astype(int)
    )
    causes.insert(0, "root_cause_ko", [ko(c, ROOT_CAUSE) for c in causes["root_cause_description"]])
    st.dataframe(
        causes,
        hide_index=True,
        width="stretch",
        height=388,
        column_config={
            "root_cause_ko": st.column_config.TextColumn("원인", width=150),
            "root_cause_description": st.column_config.TextColumn("원문", width=150),
            "n_recall_events": count_column("리콜 이벤트 수", causes["n_recall_events"]),
        },
    )
    st.caption(NOTICE_CAUSES)


def show_recall_table(data: dict, code: str) -> None:
    heading(f"리콜 목록 ({code})", "all")
    rows = data["recalls"][data["recalls"]["product_code"] == code]
    if rows.empty:
        st.markdown(NO_RECALLS)
        return
    st.markdown("리콜 표")
    table = rows[RECALL_COLUMNS].reset_index(drop=True)
    table["root_cause_display"] = [ko_joined(c, ROOT_CAUSE, " / ") for c in table["root_cause_display"]]
    table["recall_status"] = [ko(s, RECALL_STATUS) for s in table["recall_status"]]
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "event_date_initiated": st.column_config.TextColumn("개시일", width=100),
            "root_cause_display": st.column_config.TextColumn("원인", width="medium"),
            "reason_summary": st.column_config.TextColumn("사유 요약(원문)", width="large"),
            "recall_status": st.column_config.TextColumn("상태", width=130),
        },
    )
    st.caption("사유 요약은 FDA 원문(영어)이다. 원인·상태는 참고 번역(D-031)")


def show_phl_cases(data: dict) -> None:
    heading("PHL 사례 목록")
    st.markdown(f'<div class="rds-phl"><strong>{NOTICE_PHL}</strong></div>', unsafe_allow_html=True)
    phl = data["phl"].copy()
    phl["event_type"] = [ko(e, EVENT_TYPE) for e in phl["event_type"]]
    phl["problems"] = [ko_joined(p, PROBLEM, "; ") for p in phl["problems"]]
    phl["summary_report_flag"] = [ko(f, YES_NO) for f in phl["summary_report_flag"]]
    st.dataframe(
        phl,
        hide_index=True,
        width="stretch",
        column_config={
            "date_received": st.column_config.TextColumn("접수일", width=100),
            "brand_name": st.column_config.TextColumn("브랜드", width="medium"),
            "manufacturer_norm": st.column_config.TextColumn("제조사", width="medium"),
            "event_type": st.column_config.TextColumn("보고 유형", width=90),
            "problems": st.column_config.TextColumn("문제", width="large"),
            "summary_report_flag": st.column_config.TextColumn("요약 보고", width=90),
        },
    )


def card(name: str):
    """흰 카드(OWID 차트 카드처럼 한 덩어리 = 한 질문). 키로 CSS를 붙인다."""
    return st.container(border=True, key=f"card_{name}")


def main() -> None:
    st.set_page_config(page_title="로봇 의료기기 보고·리콜 현황", page_icon="🦾", layout="wide")
    st.html(CSS)
    try:
        data = load_data(app_dir())
    except Exception:  # 파일 없음·깨짐: 오류 한 줄만, 숫자는 그리지 않는다 (PRD §5 상태 전이)
        st.error(LOAD_ERROR)
        return

    meta = data["meta"]
    devices = meta.get("devices", {})
    st.title("로봇 의료기기 보고·리콜 현황")
    st.caption(SUBTITLE)
    code = st.radio(
        "제품코드",
        CODES,
        index=0,
        horizontal=True,
        key="code",
        format_func=lambda c: f"{c} — {ko(devices[c]['device_name'], DEVICE_NAME)}" if c in devices else c,
    )
    show_header(data, code)
    # C17 (D-037): 화면의 모든 구역(NAY·PHL)을 한 Excel로. 누를 때만 만들고 앱을 다시 그리지 않는다.
    # C17b (D-043): ASGI 배포에서는 서버 메모리(/media) 대신 app.py의 /report.xlsx 경로로 받는다.
    snap = snapshot_date(meta)
    if os.environ.get(REPORT_ROUTE_ENV) == "1":
        st.link_button("리포트 내보내기 (Excel)", REPORT_PATH, icon=":material/download:", key="report_xlsx",
                       help=REPORT_HELP)
    else:
        st.download_button(
            "리포트 내보내기 (Excel)",
            data=partial(build_report, data, REPORT_NOTICES, snap),
            file_name=report_filename(snap),
            mime=MIME,
            on_click="ignore",
            icon=":material/download:",
            key="report_xlsx",
            help=REPORT_HELP,
        )
    _section_no[0] = 0
    _group[0] = None

    if code == "NAY":
        # C19 (D-040): 기기 종류 필터. '전체'면 기존 파일 그대로, 그룹이면 구역 1·2·4·5만 재집계 값으로
        dev = data["device_groups"]  # 0건 그룹은 빈 표·차트가 되므로 선택지에서 뺀다(D-041)
        group = st.selectbox("기기 종류 (브랜드명 묶기 규칙 D-030, 제조사 아님)", [ALL_GROUPS, *dev.loc[dev["n_reports"].astype(int) > 0, "device_group"]],
                             index=0, key="device_group",
                             help="1 연도별 추이·2 문제 유형 Top 10·4 문제 유형 × 연도·5 기간을 이 기기 종류의 보고만으로 "
                                  "다시 센다. 리콜 구역과 6 기기 종류는 전체 기준")
        if group != ALL_GROUPS:
            _group[0] = (group, int(dev.loc[dev["device_group"] == group, "n_reports"].iloc[0]))
            data = group_view(data, group)
        with card("yearly"):
            show_yearly(data, snapshot_date(meta))
        left, right = st.columns(2, gap="medium")
        with left, card("top"):
            top_no, picked = show_top_problems(data)
        with right, card("causes"):
            show_recall_causes(data)
        if picked:  # C18: 2의 선택 결과. 구역 번호를 새로 매기지 않는다
            with card("narr_top"):
                st.markdown(f"**{top_no}의 원문 묶음 — {ko(picked, PROBLEM)}** ({picked})")
                show_narratives(data, picked, None, key="narr_top_table")
        with card("problem_year"):
            show_problem_year(data, snapshot_date(meta))
        lag_col, dev_col = st.columns(2, gap="medium")
        with lag_col, card("event_lag"):
            show_event_lag(data)
        with dev_col, card("device_groups"):
            show_device_groups(data)
        with card("recall_timeline"):
            show_recall_timeline(data)
        with card("recalls"):
            show_recall_table(data, code)
    else:
        with card("recalls"):
            show_recall_table(data, code)
        with card("phl"):
            show_phl_cases(data)

    st.divider()
    st.caption(f"{ATTRIBUTION_KO} · {meta['attribution']}")
    st.caption("문제 유형·리콜 원인·상태 등의 한국어는 이해를 돕는 참고 번역이며 FDA 공식 번역이 아니다(D-031)")


if __name__ == "__main__":  # app.py가 import할 때는 화면을 그리지 않는다 (D-043)
    main()
