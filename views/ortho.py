"""정형·신경 로봇 페이지 (C41, D-067·D-069): OLO·HAW 보고 중 로봇 플랫폼 이름이 있는 보고.

data/app/ortho_*.csv·ortho_meta.json만 읽는다(src/aggregate_ortho.py). 다른 페이지 파일·값은 건드리지 않는다.
건수만 보이고 비율·발생률·플랫폼 간 비교 문구는 쓰지 않는다. 리콜은 제품 설명 글자로 플랫폼에 다중 연결한다(C42, D-071).
"""
import json

import altair as alt
import pandas as pd
import streamlit as st

from src.labels_ko import EVENT_TYPE, PROBLEM, ko
from src.ui_common import LOAD_ERROR, app_dir, show_footer, show_notice

TITLE = "정형·신경 로봇 보고 (OLO·HAW)"
CODE_NAMES = {"OLO": "OLO — 정형외과 정위 기구", "HAW": "HAW — 신경외과 정위 기구"}  # D-079: 한국어 라벨
INTRO = ("FDA 제품코드 OLO(Orthopedic Stereotaxic Instrument)와 HAW(Neurological Stereotaxic Instrument)에는 "
         "로봇과 내비게이션 장비가 함께 들어 있다. 보고서 브랜드명에 로봇 플랫폼 이름(Mazor·Mako·VELYS·ROSA 등)이 "
         "있으면 그 플랫폼의 로봇 보고로 센다.")
ALL_ROBOT = "로봇 전체"
MULTIPLE = "복수 표기"
NOT_ROBOT = "로봇 아님·미분류"
RECALL_ORDER = ["Mazor", "Mako", "VELYS", "CORI", "NAVIO", "ExcelsiusGPS", "ROSA", "neuromate", "Cirq",
                "Stealth Autoguide", "TSolution One", "CUVIS", "Skywalker", "기타 로봇(이름만)"]  # D-067 순서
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
    "리콜은 리콜 제품 설명 글자로 플랫폼에 연결했다. 제품 설명에 플랫폼 이름이 없는 로봇 리콜은 '로봇 아님·미분류'로 간다.",
    "보고 탐색·근거 부록에서는 이 로봇 보고를 한 건씩 볼 수 있다. 현황·Excel 리포트·기종 근거 요약에는 OLO·HAW가 없다.",
]
NOTICE_ASR = "2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다."


def load(base) -> dict:
    read = lambda name: pd.read_csv(base / name, dtype=str, keep_default_na=False)
    data = {"platforms": read("ortho_platforms.csv"), "yearly": read("ortho_yearly.csv"),
            "top": read("ortho_top_problems.csv"), "recalls": read("ortho_recalls.csv"),
            "meta": json.loads((base / "ortho_meta.json").read_text(encoding="utf-8"))}
    for key in ("platforms", "yearly", "top"):
        data[key]["n_reports"] = data[key]["n_reports"].astype(int)
    data["recalls"]["n_products"] = data["recalls"]["n_products"].astype(int)
    return data


def summary_line(m: dict, code: str) -> str:
    return (f"{code} 보고 {m['events']:,}건 중 로봇 플랫폼 이름이 있는 보고 **{m['robot']:,}건**, "
            f"로봇 아님·미분류 **{m['not_robot']:,}건**")


def card(name: str):
    """현황 페이지와 같은 흰 카드(D-079)."""
    return st.container(border=True, key=f"card_ortho_{name}")


def show_platforms(data: dict, code: str) -> None:
    st.subheader("1. 플랫폼별 보고 수")
    st.caption("브랜드명에서 찾은 플랫폼별 보고 수. 순서는 규칙에서 정한 고정 순서이며 많고 적음의 순위가 아니다")
    t = data["platforms"][data["platforms"]["product_code"] == code][["platform", "n_reports"]].copy()
    st.dataframe(t, hide_index=True, width=420, column_config={
        "platform": st.column_config.TextColumn("플랫폼", width=200),
        "n_reports": st.column_config.NumberColumn("보고 수", format="localized", width=120),
    })
    notes = [f"**{p}**: {PLATFORM_NOTES[p]}" for p in t["platform"] if p in PLATFORM_NOTES]
    if notes:
        st.caption(" · ".join(notes))


def year_label(year: str, partial: str) -> str:
    return f"{year}*" if partial == "True" else year


def show_yearly(data: dict, code: str, y_last: int, snapshot: str) -> None:
    st.subheader("2. 연도별 보고 추이")
    y = data["yearly"][data["yearly"]["product_code"] == code]
    options = list(dict.fromkeys(y["selection"]))  # 파일 순서 = 로봇 전체 → 규칙 순서
    picked = st.selectbox("플랫폼", options, key=f"ortho_platform_{code}")
    st.caption(f"FDA 접수 연도별 보고 수. 막대는 보고 유형별 누적, 막대 위 숫자는 연도 합계(가장 큰 해의 10% 이상인 해만 표시, 나머지는 막대에 마우스를 올리면 보임) · "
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
        y=alt.Y("sum(n_reports):Q", title=None, scale=alt.Scale(domainMax=int(totals["n_reports"].max()) * 1.2),
                axis=alt.Axis(format="~s", gridColor="#eceff3", domain=False, ticks=False)),
        color=alt.Color("event_label:N", sort=labels_all, scale=alt.Scale(domain=labels_all, range=CATEGORY_COLORS),
                        legend=alt.Legend(title="보고 유형", orient="top", direction="horizontal")),
        order=alt.Order("cat_order:Q"),
        tooltip=[alt.Tooltip("year", title="연도"), alt.Tooltip("event_label", title="보고 유형"),
                 alt.Tooltip("n_reports", title="보고 수", format=",")],
    ).transform_calculate(cat_order=f"indexof({CATEGORIES}, datum.event_category)")
    text = alt.Chart(totals).mark_text(angle=270, align="left", baseline="middle", dx=4, fontSize=11, color="#3d434b").encode(
        x=x, y="n_reports:Q", text=alt.Text("n_reports:Q", format=",")
    ).transform_filter(alt.datum.n_reports >= int(totals["n_reports"].max()) * 0.1)  # D-079: 겹침 방지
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


def recall_summary(recalls: pd.DataFrame, code: str) -> str:
    r = recalls[recalls["product_code"] == code]
    robot = int((r["platforms"] != NOT_ROBOT).sum())
    return (f"{code} 리콜 {len(r):,}건 중 제품 설명에 로봇 플랫폼 이름이 있는 리콜 **{robot:,}건**, "
            f"로봇 아님·미분류 **{len(r) - robot:,}건**")


def recall_platform_counts(recalls: pd.DataFrame, code: str) -> pd.DataFrame:
    """플랫폼별 리콜 수(한 리콜이 여러 플랫폼에 잡힘). 순서 = 처음 나온 순서가 아니라 규칙 순서."""
    r = recalls[(recalls["product_code"] == code) & (recalls["platforms"] != NOT_ROBOT)]
    found = r["platforms"].str.split("; ").explode()
    counts = found.value_counts()
    order = [p for p in RECALL_ORDER if p in counts.index]
    return pd.DataFrame({"platform": order, "n_recalls": [int(counts[p]) for p in order]})


def show_recalls(data: dict, code: str) -> None:
    st.subheader("4. 리콜")
    recalls = data["recalls"]
    st.markdown(recall_summary(recalls, code))
    st.caption("리콜 수 = 고유 리콜 이벤트 수. 리콜 제품 설명에 있는 플랫폼 이름으로 연결했다. "
               "리콜 수는 플랫폼의 안전성 비교가 아니며, 보고와의 원인·시간 관계를 뜻하지 않는다")
    counts = recall_platform_counts(recalls, code)
    if counts.empty:
        st.write("해당 없음")
        return
    st.dataframe(counts, hide_index=True, width=420, column_config={
        "platform": st.column_config.TextColumn("플랫폼", width=170),
        "n_recalls": st.column_config.NumberColumn("리콜 수", format="localized", width=100),
    })
    st.caption("한 리콜의 제품 설명에 여러 플랫폼 이름이 있으면 각 플랫폼에 모두 센다. 그래서 플랫폼별 합은 로봇 리콜 수와 "
               "다를 수 있다. 순서는 규칙에서 정한 고정 순서다")
    t = recalls[(recalls["product_code"] == code) & (recalls["platforms"] != NOT_ROBOT)]
    st.dataframe(t[["event_date_initiated", "root_cause_display", "recall_status", "platforms", "n_products",
                    "reason_summary"]], hide_index=True, width="stretch", column_config={
        "event_date_initiated": st.column_config.TextColumn("개시일", width=100),
        "root_cause_display": st.column_config.TextColumn("원인", width=160),
        "recall_status": st.column_config.TextColumn("상태", width=90),
        "platforms": st.column_config.TextColumn("플랫폼", width=140),
        "n_products": st.column_config.NumberColumn("제품 수", width=70),
        "reason_summary": st.column_config.TextColumn("사유 요약(원문)"),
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
    with card("platforms"):
        show_platforms(data, code)
    with card("yearly"):
        show_yearly(data, code, int(meta["y_last"]), snapshot)
    with card("top"):
        show_top(data, code, m)
    with card("recalls"):
        show_recalls(data, code)
    st.subheader("읽을 때 주의")
    st.markdown("\n".join(f"- {s}" for s in LIMITS))
    show_footer()


main()
