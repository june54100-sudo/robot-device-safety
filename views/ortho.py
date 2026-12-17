"""정형·신경 로봇 페이지 (C41, D-067·D-069): OLO·HAW 보고 중 로봇 플랫폼 이름이 있는 보고.

data/app/ortho_*.csv·ortho_meta.json만 읽는다(src/aggregate_ortho.py). 다른 페이지 파일·값은 건드리지 않는다.
건수만 보이고 비율·발생률·플랫폼 간 비교 문구는 쓰지 않는다. 리콜은 이 페이지에 없다(D-069).
"""
import json

import altair as alt
import pandas as pd
import streamlit as st

from src.labels_ko import EVENT_TYPE, PROBLEM, ko
from src.ui_common import LOAD_ERROR, app_dir, show_footer, show_notice

TITLE = "정형·신경 로봇 보고 (OLO·HAW)"
CODE_NAMES = {"OLO": "OLO · Orthopedic Stereotaxic Instrument (정형외과 정위 기구)",
              "HAW": "HAW · Neurological Stereotaxic Instrument (신경외과 정위 기구)"}
INTRO = ("두 제품코드에는 로봇과 내비게이션 장비가 함께 들어 있다. 보고서 브랜드명(brand_name)에 "
         "로봇 플랫폼 이름(Mazor·Mako·VELYS·ROSA 등)이 있으면 그 플랫폼의 로봇 보고로 센다.")
ALL_ROBOT = "로봇 전체"
MULTIPLE = "복수 표기"
NOT_ROBOT = "로봇 아님·미분류"
CATEGORIES = ["Malfunction", "Injury", "Death", "Other/Unknown"]
CATEGORY_COLORS = ["#257de0", "#f47230", "#6a4ce2", "#b8bec6"]  # 현황 페이지와 같은 범주 색
PLATFORM_NOTES = {
    "기타 로봇(이름만)": "플랫폼 이름 없이 ROBOT·ROBOTIC만 있는 브랜드명",
    MULTIPLE: "두 플랫폼 이름이 함께 있는 브랜드명. 로봇 합계에는 넣고 플랫폼별 추이에는 넣지 않는다",
    NOT_ROBOT: "플랫폼 이름이 없는 보고(내비게이션 장비, 이름 없는 부속품 등). 로봇 집계에서 뺀다",
}
LIMITS = [
    "판정은 브랜드명 글자만 본다. 제조사에 확인한 분류가 아니다.",
    "플랫폼 이름이 브랜드명에 없는 로봇 부속품 보고는 '로봇 아님·미분류'로 가서 로봇 보고 수가 실제보다 적을 수 있다.",
    "StealthStation 등 내비게이션 장비 보고는 로봇이 아니어서 '로봇 아님·미분류'에 있다.",
    "플랫폼별 보고 수는 시장 규모·사용량이 달라 서로 비교할 수 없다. 보고 수는 발생률이 아니다.",
    "이 페이지에는 리콜이 없다. 보고 탐색·근거 부록·Excel 리포트에도 OLO·HAW는 아직 들어 있지 않다.",
]
NOTICE_ASR = "2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다."


def load(base) -> dict:
    read = lambda name: pd.read_csv(base / name, dtype=str, keep_default_na=False)
    data = {"platforms": read("ortho_platforms.csv"), "yearly": read("ortho_yearly.csv"),
            "top": read("ortho_top_problems.csv"),
            "meta": json.loads((base / "ortho_meta.json").read_text(encoding="utf-8"))}
    for key in ("platforms", "yearly", "top"):
        data[key]["n_reports"] = data[key]["n_reports"].astype(int)
    return data


def summary_line(m: dict, code: str) -> str:
    return (f"{code} 보고 {m['events']:,}건 중 로봇 플랫폼 이름이 있는 보고 **{m['robot']:,}건**, "
            f"로봇 아님·미분류 **{m['not_robot']:,}건**")


def show_platforms(data: dict, code: str) -> None:
    st.subheader("1. 플랫폼별 보고 수")
    st.caption("브랜드명에서 찾은 플랫폼별 보고 수. 순서는 규칙에서 정한 고정 순서이며 많고 적음의 순위가 아니다")
    t = data["platforms"][data["platforms"]["product_code"] == code][["platform", "n_reports"]].copy()
    t["note"] = [PLATFORM_NOTES.get(p, "") for p in t["platform"]]
    st.dataframe(t, hide_index=True, width="stretch", column_config={
        "platform": st.column_config.TextColumn("플랫폼", width=170),
        "n_reports": st.column_config.NumberColumn("보고 수", format="localized", width=100),
        "note": st.column_config.TextColumn("설명"),
    })


def year_label(year: str, partial: str) -> str:
    return f"{year}*" if partial == "True" else year


def show_yearly(data: dict, code: str, y_last: int, snapshot: str) -> None:
    st.subheader("2. 연도별 보고 추이")
    y = data["yearly"][data["yearly"]["product_code"] == code]
    options = list(dict.fromkeys(y["selection"]))  # 파일 순서 = 로봇 전체 → 규칙 순서
    picked = st.selectbox("플랫폼", options, key=f"ortho_platform_{code}")
    st.caption(f"접수 연도(date_received)별 보고 수. 막대는 보고 유형(event_type)별 누적, 막대 위 숫자는 연도 합계 · "
               f"선택: {picked}")
    df = y[y["selection"] == picked].copy()
    df["event_label"] = [ko(c, EVENT_TYPE) for c in df["event_category"]]
    df["year_label"] = [year_label(a, b) for a, b in zip(df["year"], df["is_partial_year"])]
    totals = df.groupby(["year", "year_label"], as_index=False)["n_reports"].sum().sort_values("year")
    order = list(totals["year_label"])
    labels_all = [ko(c, EVENT_TYPE) for c in CATEGORIES]
    x = alt.X("year_label:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, ticks=False, domainColor="#c9ced6"))
    bars = alt.Chart(df).mark_bar(stroke="#ffffff", strokeWidth=1).encode(
        x=x,
        y=alt.Y("sum(n_reports):Q", title=None, axis=alt.Axis(format="~s", gridColor="#eceff3", domain=False, ticks=False)),
        color=alt.Color("event_label:N", sort=labels_all, scale=alt.Scale(domain=labels_all, range=CATEGORY_COLORS),
                        legend=alt.Legend(title="보고 유형", orient="top", direction="horizontal")),
        order=alt.Order("cat_order:Q"),
        tooltip=[alt.Tooltip("year", title="연도"), alt.Tooltip("event_label", title="보고 유형"),
                 alt.Tooltip("n_reports", title="보고 수", format=",")],
    ).transform_calculate(cat_order=f"indexof({CATEGORIES}, datum.event_category)")
    text = alt.Chart(totals).mark_text(dy=-7, fontSize=11, color="#3d434b").encode(
        x=x, y="n_reports:Q", text=alt.Text("n_reports:Q", format=","))
    chart = (bars + text).properties(height=340).configure(background="#ffffff").configure_view(stroke=None)
    st.altair_chart(chart, width="stretch")
    st.caption(f"\\* {y_last}년은 부분 연도(~{snapshot}). {NOTICE_ASR}")


def show_top(data: dict, code: str, m: dict) -> None:
    st.subheader("3. 로봇 보고 문제 유형 Top 10")
    st.caption(f"{code} 로봇 보고(플랫폼 전체)에서 문제 유형별 보고 수. 10위 동점은 모두 보인다. "
               f"한 보고에 문제 유형이 여러 개일 수 있다. 문제 유형이 없는 로봇 보고 {m['robot_no_problem']:,}건")
    t = data["top"][data["top"]["product_code"] == code][["rank", "problem", "n_reports"]].copy()
    t.insert(1, "problem_ko", [ko(p, PROBLEM) for p in t["problem"]])
    st.dataframe(t, hide_index=True, width="stretch", column_config={
        "rank": st.column_config.TextColumn("순위", width=48),
        "problem_ko": st.column_config.TextColumn("문제 유형", width=220),
        "problem": st.column_config.TextColumn("원문", width=220),
        "n_reports": st.column_config.NumberColumn("보고 수", format="localized", width=100),
    })


def main() -> None:
    st.title(TITLE)
    show_notice()
    try:
        data = load(app_dir())
    except Exception:
        st.error(LOAD_ERROR)
        show_footer()
        return
    meta = data["meta"]
    codes = list(meta["codes"])
    snapshot = max(m["fetched_at"] for m in meta["codes"].values())[:10]
    updated = ", ".join(f"{c} {meta['codes'][c]['last_updated']}" for c in codes)
    st.write(INTRO)
    st.markdown(f'<div class="rds-meta">스냅샷 {snapshot} 수집 · openFDA 이상사례 갱신일: {updated}</div>',
                unsafe_allow_html=True)
    code = st.radio("제품코드", codes, key="ortho_code", horizontal=True, format_func=lambda c: CODE_NAMES.get(c, c))
    m = meta["codes"][code]
    st.markdown(summary_line(m, code))
    show_platforms(data, code)
    show_yearly(data, code, int(meta["y_last"]), snapshot)
    show_top(data, code, m)
    st.subheader("읽을 때 주의")
    st.markdown("\n".join(f"- {s}" for s in LIMITS))
    show_footer()


main()
