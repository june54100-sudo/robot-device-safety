"""리콜 페이지 (C22, D-045): 리콜 1건 선택 → 상세 + 제품 설명 + 연결된 기기 종류의 연도별 보고 수.

리콜 표는 현황 '리콜 목록'과 같은 행·같은 순서. 기기 종류 연결은 D-045(제품 설명 다중 연결, NAY만).
보고 수는 nay_group_yearly.csv 값 그대로(4범주 합). 리콜과 보고 사이의 원인·시간 관계를 주장하지 않는다.
"""
import json

import altair as alt
import pandas as pd
import streamlit as st

from src.labels_ko import DEVICE_NAME, RECALL_STATUS, ROOT_CAUSE, ko, ko_joined
from src import share
from src.device_timeline import CLEARANCE, RECALL, annual_counts, timeline_chart
from src.recall_links import NO_LINK, event_groups
from src.ui_common import (CODES, HELP_RECALL_GROUP, LOAD_ERROR, app_dir, load_data, recall_scope, show_footer,
                           show_notice,
                           snapshot_date)

TITLE = "리콜"
INTRO = "리콜 한 건을 골라 상세와 제품 설명을 보고, 그 제품 설명에 나온 기기 종류의 연도별 보고 수를 나란히 본다."
NO_RECALLS = "해당 없음(리콜 0건)"
SELECT_HINT = "표에서 리콜 한 건을 고르면 아래에 상세가 보입니다."
LINK_NOTE = ("같은 기기 종류의 보고 건수를 나란히 둘 뿐, 리콜과 보고 사이의 원인이나 시간 관계를 뜻하지 않는다. "
             "기기 종류는 리콜 제품 설명의 글자로만 연결했다")
NO_LINK_TEXT = "이 리콜의 제품 설명에서 기기 종류를 찾지 못했다('연결 없음'). 보고 수를 나란히 두지 않는다."
PHL_NOTE = "PHL은 기기 종류 구분이 없어(NAY에만 있음) 보고 수를 나란히 두지 않는다."
BAR_COLOR, MARK_COLOR = "#257de0", "#e0a100"
TIMELINE_NOTE = "제품코드와 연도를 기준으로 나란히 표시했다. 개별 허가·리콜·보고 간 연결이나 인과관계를 뜻하지 않는다."


def load() -> tuple[dict, pd.DataFrame]:
    base = app_dir()
    data = load_data(base)
    products = pd.read_csv(base / "recall_products.csv", dtype=str, keep_default_na=False)
    return data, products


def show_timeline(data: dict, code: str) -> None:
    with st.container(key="card_recall_timeline"):
        st.subheader("510(k) 허가·리콜·보고 타임라인")
        try:
            path = app_dir() / "clearances_yearly.json"
            entry = json.loads(path.read_text(encoding="utf-8"))[code]
        except (OSError, ValueError, KeyError):
            st.info("510(k) 스냅샷을 불러올 수 없습니다.")
            return
        st.caption(TIMELINE_NOTE)
        st.caption(
            f"510(k) 실질적 동등 결정 {entry['api_total']:,}건 · openFDA 갱신일 {entry['last_updated']} · "
            f"보고·리콜 스냅샷 {snapshot_date(data['meta'])}"
        )
        st.caption("막대는 FDA 접수 연도별 보고 건수이며 옅은 막대는 부분 연도입니다. "
                   "기호의 높이는 종류를 구분합니다. 연도별 건수는 아래 표에서 볼 수 있습니다.")
        counts = annual_counts(data, code, entry)
        st.altair_chart(timeline_chart(counts), width="stretch", key="recall_code_timeline")
        with st.expander("연도별 건수 표", icon=":material/table:"):
            st.dataframe(timeline_table(counts), hide_index=True, width="stretch", key="recall_timeline_table",
                         column_config={
                             "year": st.column_config.TextColumn("연도", width=80),
                             "reports": st.column_config.NumberColumn("보고 건수", format="localized"),
                             RECALL: st.column_config.NumberColumn("리콜 개시(고유 이벤트)", format="localized"),
                             CLEARANCE: st.column_config.NumberColumn("510(k) 결정", format="localized"),
                         })
            st.caption("차트와 같은 값입니다. 연도 뒤 * 는 부분 연도(스냅샷까지)")
        st.link_button("openFDA 510(k) 데이터 출처", "https://open.fda.gov/apis/device/510k/")


def timeline_table(counts: pd.DataFrame) -> pd.DataFrame:
    """타임라인 차트와 같은 값(annual_counts)을 표로. 연도는 문자열, 부분 연도는 * 표시."""
    year = [f"{y}*" if p else str(y) for y, p in zip(counts["year"], counts["partial"])]
    return counts[["reports", RECALL, CLEARANCE]].assign(year=year)[["year", "reports", RECALL, CLEARANCE]]


def group_year_totals(group_yearly: pd.DataFrame, group: str) -> pd.DataFrame:
    """그룹의 연도별 보고 수 = nay_group_yearly.csv의 4범주 합."""
    g = group_yearly[group_yearly["device_group"] == group].assign(n_reports=lambda d: d["n_reports"].astype(int))
    out = g.groupby(["year", "is_partial_year"], as_index=False)["n_reports"].sum()
    return out.sort_values("year", ignore_index=True)


def recall_table(recalls: pd.DataFrame, products: pd.DataFrame, code: str) -> pd.DataFrame:
    rows = recalls[recalls["product_code"] == code].reset_index(drop=True)
    p = products[products["product_code"] == code]
    n_products = p.groupby("res_event_number").size()
    groups = event_groups(p) if code == "NAY" else {}
    view = pd.DataFrame({
        "event_date_initiated": rows["event_date_initiated"],
        "root_cause_display": [ko_joined(c, ROOT_CAUSE, " / ") for c in rows["root_cause_display"]],
        "reason_summary": rows["reason_summary"],
        "recall_status": [ko(s, RECALL_STATUS) for s in rows["recall_status"]],
        "n_products": [int(n_products.get(e, 0)) for e in rows["res_event_number"]],
        "res_event_number": rows["res_event_number"],
    })
    if code == "NAY":
        view.insert(4, "device_groups", ["; ".join(groups.get(e, [NO_LINK])) for e in rows["res_event_number"]])
    return view


def group_chart(totals: pd.DataFrame, recall_year: str | None) -> alt.Chart:
    df = totals.assign(year_label=[f"{y}*" if p == "True" else y for y, p in zip(totals["year"], totals["is_partial_year"])])
    order = list(df["year_label"])
    x = alt.X("year_label:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, ticks=False, labelFontSize=10))
    bars = alt.Chart(df).mark_bar(color=BAR_COLOR).encode(
        x=x, y=alt.Y("n_reports:Q", title=None, axis=alt.Axis(format="~s", gridColor="#eceff3", domain=False)),
        tooltip=[alt.Tooltip("year", title="접수 연도"), alt.Tooltip("n_reports", title="보고 수", format=",")])
    layers = [bars]
    mark = df[df["year"] == recall_year]
    if not mark.empty:
        layers.append(alt.Chart(mark).mark_rule(color=MARK_COLOR, strokeWidth=2, strokeDash=[4, 3]).encode(x=x))
    return alt.layer(*layers).properties(height=170).configure(background="#ffffff").configure_view(
        stroke=None).configure_axis(labelColor="#5f6670")


def show_detail(row: pd.Series, recalls: pd.DataFrame, products: pd.DataFrame, data: dict, code: str) -> None:
    ev = row["res_event_number"]
    rec = recalls[(recalls["product_code"] == code) & (recalls["res_event_number"] == ev)].iloc[0]
    with st.container(border=True, key="card_recall_detail"):
        st.markdown(f"**리콜 상세 — 이벤트 {ev}**")
        items = [("개시일", rec["event_date_initiated"] or "(없음)"),
                 ("원인", ko_joined(rec["root_cause_display"], ROOT_CAUSE, " / ") or "(없음)"),
                 ("상태", ko(rec["recall_status"], RECALL_STATUS)),
                 ("사유 요약(원문)", rec["reason_summary"] or "(없음)")]
        st.markdown("\n".join(f"- **{k}:** {v}" for k, v in items))
        p = products[(products["product_code"] == code) & (products["res_event_number"] == ev)]
        st.markdown(f"**제품 {len(p)}건** (제품 설명은 FDA 원문 앞 300자)")
        cols = ["product_res_number", "device_groups", "product_description"] if code == "NAY" else \
            ["product_res_number", "product_description"]
        st.dataframe(p[cols].reset_index(drop=True), hide_index=True, width="stretch", key="recall_products",
                     column_config={"product_res_number": st.column_config.TextColumn("제품 리콜 번호", width=110),
                                    "device_groups": st.column_config.TextColumn("기기 종류", width=170,
                                                                                  help=HELP_RECALL_GROUP),
                                    "product_description": st.column_config.TextColumn("제품 설명(원문)", width="large")})
    with st.container(border=True, key="card_recall_groups"):
        st.markdown("**같은 기기 종류의 연도별 보고 수 (NAY)**")
        if code != "NAY":
            st.caption(PHL_NOTE)
            return
        groups = event_groups(p)[ev]
        if groups == [NO_LINK]:
            st.info(NO_LINK_TEXT)
            return
        st.caption(LINK_NOTE)
        recall_year = rec["event_date_initiated"][:4] or None
        if recall_year:
            st.caption(f"점선 = 리콜 개시 연도({recall_year}). 막대 = FDA 접수 연도(date_received)별 보고 수, * = 부분 연도")
        cols = st.columns(2, gap="medium")
        for i, g in enumerate(groups):
            totals = group_year_totals(data["group_yearly"], g)
            with cols[i % 2]:
                st.markdown(f"{g} — 보고 {int(totals['n_reports'].sum()):,}건")
                st.altair_chart(group_chart(totals, recall_year), width="stretch")


def main() -> None:
    st.title(TITLE)
    show_notice()
    try:
        data, products = load()
    except Exception:
        st.error(LOAD_ERROR)
        return
    meta = data["meta"]
    devices = meta.get("devices", {})
    st.caption(INTRO)
    share.init("r_code", share.parse_choice(share.param("code"), CODES), CODES[0])  # C23 공유 링크
    code = st.radio("제품코드", CODES, horizontal=True, key="r_code",
                    format_func=lambda c: f"{c} — {ko(devices[c]['device_name'], DEVICE_NAME)}" if c in devices else c)
    share.show_share(share.sync({"code": None if code == CODES[0] else code}))
    recalls = data["recalls"]
    table = recall_table(recalls, products, code)
    if table.empty:
        st.markdown(NO_RECALLS)
        show_timeline(data, code)
        show_footer(meta)
        return
    st.markdown(f"**{code} 리콜 {len(table):,}건** (고유 리콜 이벤트, R5) · 스냅샷 {snapshot_date(meta)}")
    st.caption(recall_scope(recalls[recalls["product_code"] == code], code, meta))
    event = st.dataframe(
        table, hide_index=True, width="stretch", height=380, on_select="rerun", selection_mode="single-row",
        key=f"r_table_{code}",
        column_config={
            "event_date_initiated": st.column_config.TextColumn("개시일", width=95),
            "root_cause_display": st.column_config.TextColumn("원인", width="medium"),
            "reason_summary": st.column_config.TextColumn("사유 요약(원문)", width="large"),
            "recall_status": st.column_config.TextColumn("상태", width=110),
            "device_groups": st.column_config.TextColumn("기기 종류", width="medium", help=HELP_RECALL_GROUP),
            "n_products": st.column_config.NumberColumn("제품 수", width=60),
            "res_event_number": st.column_config.TextColumn("이벤트 번호", width=90),
        },
    )
    picked = event.selection.rows if event is not None and hasattr(event, "selection") else []
    if picked:
        show_detail(table.iloc[picked[0]], recalls, products, data, code)
    else:
        st.caption(SELECT_HINT)
    st.caption("원인·상태는 참고 번역, 사유 요약·제품 설명은 FDA 원문(영어)이다")
    show_timeline(data, code)
    show_footer(meta)


main()
