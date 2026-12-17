"""홈 페이지 (C20, D-042): 이 앱이 무엇이고 어떤 데이터를 언제 받았는지, 어디로 가면 되는지.

숫자는 데이터 범위(코드별 보고 수·리콜 수)만 보인다. 질문(Q1–Q3)의 답이나 순위를 앞세우지 않는다(D-015).
"""
import pandas as pd
import streamlit as st

from src.labels_ko import DEVICE_NAME, ko
from src.ui_common import CODES, LOAD_ERROR, app_dir, load_data, show_footer, show_notice, snapshot_date

TITLE = "로봇 의료기기 안전정보"
INTRO = "미국 FDA에 접수된 로봇 의료기기 이상사례 보고와 리콜을 한국어로 탐색하고, 근거가 되는 원문을 확인하세요."
SCOPE_COLUMNS = ["code", "device", "n_reports", "n_recalls", "event_updated", "recall_updated"]
PRIMARY_LINKS = [
    ("status", "현황", ":material/bar_chart:", "연도별 보고 추이와 문제 유형을 차트로 봅니다."),
    ("explore", "보고 탐색", ":material/search:", "조건과 키워드로 보고를 찾아 FDA 원문을 확인합니다."),
    ("recalls", "리콜", ":material/assignment_return:", "리콜 상세와 510(k) 결정 타임라인을 봅니다."),
]
SECONDARY_LINKS = [
    ("appendix", "근거 부록", ":material/file_download:", "기기와 기간을 골라 원문 근거와 검토 의견 양식을 Excel로 받습니다."),
    ("kr_holdings", "국내 보유 현황", ":material/local_hospital:", "심평원에 신고된 로봇수술기 보유 현황을 봅니다."),
    ("guide", "읽는 법·용어집", ":material/menu_book:", "데이터 범위와 용어, 집계 규칙을 확인합니다."),
]


def navigation_cards(links: list[tuple[str, str, str, str]]) -> None:
    for column, (page, label, icon, description) in zip(st.columns(len(links)), links):
        with column, st.container(key=f"home_action_{page}"):
            st.page_link(f"views/{page}.py", label=label, icon=icon, width="stretch")
            st.caption(description)


def scope_table(data: dict) -> pd.DataFrame:
    """코드별 데이터 범위: 보고 수(R1 후), 리콜 이벤트 수(R5, 리콜 표 행 수), openFDA 갱신일."""
    meta = data["meta"]
    recalls = data["recalls"]
    rows = []
    for code in CODES:
        snap = meta["snapshot"]
        rows.append({
            "code": code,
            "device": ko(meta.get("devices", {}).get(code, {}).get("device_name", ""), DEVICE_NAME),
            "n_reports": int(meta["totals"][code]["after_r1"]),
            "n_recalls": int((recalls["product_code"] == code).sum()),
            "event_updated": (snap.get(f"event/{code}") or {}).get("last_updated") or "미상",
            "recall_updated": (snap.get(f"recall/{code}") or {}).get("last_updated") or "미상",
        })
    return pd.DataFrame(rows, columns=SCOPE_COLUMNS)


def main() -> None:
    with st.container(key="home_intro"):
        st.title(TITLE)
        st.caption(INTRO)
    show_notice()
    try:
        data = load_data(app_dir())
    except Exception:
        st.error(LOAD_ERROR)
        return
    navigation_cards(PRIMARY_LINKS)
    navigation_cards(SECONDARY_LINKS)

    with st.container(key="card_home_scope"):
        st.subheader("데이터 범위")
        st.dataframe(
            scope_table(data),
            hide_index=True,
            width="stretch",
            column_config={
                "code": st.column_config.TextColumn("제품코드", width=80),
                "device": st.column_config.TextColumn("기기 종류", width="medium"),
                "n_reports": st.column_config.NumberColumn("이상사례 보고 수", format="localized"),
                "n_recalls": st.column_config.NumberColumn("리콜 이벤트 수", format="localized"),
                "event_updated": st.column_config.TextColumn("보고 openFDA 갱신일"),
                "recall_updated": st.column_config.TextColumn("리콜 openFDA 갱신일"),
            },
        )
        st.caption(f"스냅샷 {snapshot_date(data['meta'])} 수집. 보고 수는 같은 보고의 후속 보고를 1건으로 센 값(R1), "
                   "리콜 수는 고유 리콜 이벤트 수(R5)")

    show_footer(data["meta"])


main()
